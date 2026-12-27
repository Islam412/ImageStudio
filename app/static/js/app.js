const input = document.getElementById("files");
const folderInput = document.getElementById("folderFiles");
const drop = document.getElementById("dropZone");
const summary = document.getElementById("fileSummary");
const button = document.getElementById("processBtn");
const statusBox = document.getElementById("engineStatus");
let selectedFiles = [];

async function checkEngine(){
  try {
    const response = await fetch("/api/health");
    const data = await response.json();
    statusBox.textContent = data.background_removal_available
      ? "محرك إزالة الخلفية جاهز"
      : "محرك إزالة الخلفية غير مثبت";
    statusBox.style.color = data.background_removal_available ? "#57d6a0" : "#ffc477";
  } catch { statusBox.textContent = "تعذر فحص حالة المحرك"; }
}
checkEngine();

const IMAGE_EXT = /\.(jpe?g|png|webp|bmp|tiff?)$/i;
const backgroundSelect = document.getElementById("background");
const enhancementSelect = document.getElementById("enhancement");
const zipButton = document.getElementById("zipLink");
let busy = false;

function updateSelection(){
  summary.textContent = selectedFiles.length ? `تم اختيار ${selectedFiles.length} صورة` : "لم يتم اختيار صور بعد";
  button.disabled = busy || selectedFiles.length === 0;
}

const fileKey = f => `${f.webkitRelativePath || f.name}|${f.size}|${f.lastModified}`;

function addFiles(files){
  if (busy) return;
  const seen = new Set(selectedFiles.map(fileKey));
  for (const file of Array.from(files || [])) {
    const key = fileKey(file);
    if (IMAGE_EXT.test(file.name) && !seen.has(key)) { selectedFiles.push(file); seen.add(key); }
  }
  updateSelection();
}

async function readEntry(entry){
  if (entry.isFile) return [await new Promise((ok, fail) => entry.file(ok, fail))];
  const reader = entry.createReader();
  const files = [];
  // readEntries returns results in chunks, so keep reading until it is empty.
  for (;;) {
    const batch = await new Promise((ok, fail) => reader.readEntries(ok, fail));
    if (!batch.length) return files;
    for (const child of batch) files.push(...await readEntry(child));
  }
}

document.getElementById("pickImages").addEventListener("click", () => input.click());
document.getElementById("pickFolder").addEventListener("click", () => folderInput.click());
document.getElementById("clearFiles").addEventListener("click", () => { selectedFiles = []; updateSelection(); });
drop.addEventListener("click", e => { if (!busy && !e.target.closest("button, input")) input.click(); });
input.addEventListener("change", () => { addFiles(input.files); input.value = ""; });
folderInput.addEventListener("change", () => { addFiles(folderInput.files); folderInput.value = ""; });
// Stop the browser from opening a file dropped outside the drop zone.
for (const type of ["dragover", "drop"]) window.addEventListener(type, e => e.preventDefault());
drop.addEventListener("dragover", () => drop.classList.add("drag"));
drop.addEventListener("dragleave", e => { if (!drop.contains(e.relatedTarget)) drop.classList.remove("drag"); });
drop.addEventListener("drop", async e => {
  drop.classList.remove("drag");
  // Entries must be collected before the first await.
  const entries = Array.from(e.dataTransfer.items || []).map(i => i.webkitGetAsEntry?.()).filter(Boolean);
  const plain = Array.from(e.dataTransfer.files || []);
  try {
    addFiles(entries.length ? (await Promise.all(entries.map(readEntry))).flat() : plain);
  } catch { addFiles(plain); }
});

async function processOne(file, background, enhancement){
  try {
    const form = new FormData();
    form.append("files", file);
    form.append("background", background);
    form.append("enhancement", enhancement);
    const response = await fetch("/api/process", {method:"POST", body:form});
    if (!response.ok) {
      const problem = await response.json().catch(() => ({}));
      throw new Error(typeof problem.detail === "string" ? problem.detail : "حدث خطأ أثناء المعالجة");
    }
    return (await response.json()).results[0];
  } catch (error) {
    // One failed request must not stop the rest of the batch.
    return {original_name: file.name, error: error.message};
  }
}

button.addEventListener("click", async () => {
  if (busy || !selectedFiles.length) return;
  busy = true;
  const files = [...selectedFiles];
  const background = backgroundSelect.value;
  const enhancement = enhancementSelect.value;
  const controls = [backgroundSelect, enhancementSelect, ...drop.querySelectorAll("button")];
  controls.forEach(c => c.disabled = true);
  button.disabled = true;
  button.textContent = "جاري المعالجة...";

  const wrap = document.getElementById("progressWrap");
  const bar = document.getElementById("progressBar");
  const pct = document.getElementById("progressPct");
  const label = document.getElementById("progressLabel");
  const section = document.getElementById("resultsSection");
  const grid = document.getElementById("resultGrid");
  wrap.hidden = false; bar.style.width = "0%"; pct.textContent = "0%";
  zipButton.hidden = true; grid.replaceChildren(); section.hidden = true;
  document.getElementById("activityLog").replaceChildren();
  addActivity("بدأت العملية", "info");

  const total = files.length;
  const successful = [];
  let next = 0, done = 0, failed = 0;
  label.textContent = `جاري معالجة ${total} صورة...`;

  async function worker(){
    while (next < total) {
      const index = next++;
      const file = files[index];
      addActivity(`(${index + 1}/${total}) جاري المعالجة: ${file.name}`, "working");
      const item = await processOne(file, background, enhancement);
      done++;
      if (item.filename) {
        successful.push(item.filename);
        addActivity(`(${index + 1}/${total}) اكتملت: ${item.original_name}`, "success");
      } else {
        failed++;
        addActivity(`(${index + 1}/${total}) فشلت: ${item.original_name} — ${item.error}`, "error");
      }
      const progress = Math.round(done / total * 100);
      bar.style.width = `${progress}%`; pct.textContent = `${progress}%`;
      grid.append(resultCard(item));
      document.getElementById("resultSummary").textContent = `نجح ${successful.length} · فشل ${failed}`;
      section.hidden = false;
    }
  }

  try {
    // Upscaling is memory-hungry, so it runs one image at a time.
    await Promise.all(Array.from({length: enhancement === "off" ? 2 : 1}, worker));
    label.textContent = `اكتملت معالجة ${total} صورة`;
    addActivity(`انتهت العملية: ${successful.length} ناجحة، ${failed} فاشلة`, failed ? "info" : "success");
    if (successful.length) {
      zipButton.hidden = false;
      zipButton.onclick = () => downloadAll(successful);
    }
    section.scrollIntoView({behavior:"smooth"});
  } finally {
    busy = false;
    controls.forEach(c => c.disabled = false);
    button.textContent = "ابدأ معالجة الصور";
    updateSelection();
  }
});

function addActivity(message, type="info") {
  const activity = document.getElementById("activityLog");
  const line = document.createElement("div");
  line.className = `activityItem ${type}`;
  const time = new Date().toLocaleTimeString("ar-EG");
  line.textContent = `${time} — ${message}`;
  activity.append(line);
  activity.scrollTop = activity.scrollHeight;
}

async function downloadAll(filenames) {
  const btn = document.getElementById("zipLink");
  btn.disabled = true; btn.textContent = "جاري تجهيز ZIP...";
  addActivity(`جاري تجهيز ملف ZIP لعدد ${filenames.length} صورة`, "working");
  try {
    const response = await fetch("/api/create-zip", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({filenames})
    });
    if (!response.ok) throw new Error("تعذر تجهيز ملف ZIP");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "ImageStudio_Results.zip";
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
    addActivity("تم تنزيل ملف ZIP بنجاح", "success");
  } catch (e) { addActivity(`فشل إنشاء ZIP: ${e.message}`, "error"); alert(e.message); }
  finally { btn.disabled = false; btn.textContent = "تحميل الكل ZIP"; }
}

function resultCard(item){
  const card = document.createElement("article"); card.className = "card";
  const body = document.createElement("div"); body.className = "cardBody";
  const name = document.createElement("div"); name.className = "filename"; name.textContent = item.original_name || "صورة";
  body.append(name);
  if (item.error) {
    const error = document.createElement("p"); error.className = "error"; error.textContent = item.error; body.append(error);
  } else {
    const preview = document.createElement("div"); preview.className = "preview";
    const img = document.createElement("img"); img.loading = "lazy"; img.decoding = "async";
    img.src = item.preview_url; img.alt = "معاينة الصورة"; preview.append(img);
    const link = document.createElement("a"); link.className = "download"; link.href = item.download_url; link.download = ""; link.textContent = "تحميل PNG";
    card.append(preview); body.append(link);
  }
  card.append(body);
  return card;
}
