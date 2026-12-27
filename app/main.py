from contextlib import asynccontextmanager
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import quote
import asyncio
import logging
import os
import threading

from fastapi.concurrency import run_in_threadpool
from starlette.background import BackgroundTask
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, OUTPUT_DIR, MAX_FILE_BYTES
from app.services.image_processor import (
    create_zip, download_name, get_rembg_session, process_image, thumbnail_path,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("ImageStudio")

# عدد الصور التي تُعالج في نفس الوقت.
_PROCESS_SLOTS = asyncio.Semaphore(min(2, os.cpu_count() or 1))


def _rembg_installed() -> bool:
    return all(find_spec(name) is not None for name in ("rembg", "onnxruntime"))


def _warm_up() -> None:
    # Load the model in the background so the first image does not wait for it.
    try:
        get_rembg_session()
    except (Exception, SystemExit):
        logger.warning("Background-removal warm-up failed", exc_info=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if _rembg_installed():
        threading.Thread(target=_warm_up, daemon=True).start()
    yield


app = FastAPI(title="ImageStudio", version="2.2.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "app" / "static"), name="static")


@app.get("/")
async def home():
    return FileResponse(BASE_DIR / "app" / "templates" / "index.html")


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "background_removal_available": _rembg_installed(),
        "max_file_mb": MAX_FILE_BYTES // (1024 * 1024),
    }


@app.post("/api/process")
async def process_files(
    files: list[UploadFile] = File(...),
    background: str = Form("white"),
    enhancement: str = Form("off"),
):
    if not files:
        raise HTTPException(400, "اختر صورة واحدة على الأقل.")

    results = []
    total = len(files)
    logger.info("Batch started | files=%s | background=%s | enhancement=%s", total, background, enhancement)
    for index, uploaded in enumerate(files, start=1):
        filename = uploaded.filename or "image"
        logger.info("[%s/%s] Received: %s", index, total, filename)
        try:
            # Read one byte past the limit so oversized files are rejected early.
            data = await uploaded.read(MAX_FILE_BYTES + 1)
            # CPU-heavy work runs off the event loop so the server stays responsive.
            async with _PROCESS_SLOTS:
                output_name, _ = await run_in_threadpool(
                    process_image, data, filename, background, enhancement
                )
            logger.info("[%s/%s] SUCCESS: %s -> %s", index, total, filename, output_name)
            results.append({
                "original_name": filename,
                "filename": output_name,
                "download_url": f"/api/download/{quote(output_name)}",
                "preview_url": f"/api/preview/{quote(output_name)}",
            })
        except (ValueError, RuntimeError) as exc:
            logger.exception("[%s/%s] FAILED: %s | %s", index, total, filename, exc)
            results.append({"original_name": filename, "error": str(exc)})
        except Exception:
            logger.exception("[%s/%s] FAILED: %s", index, total, filename)
            results.append({"original_name": filename, "error": "تعذرت معالجة الصورة (قد تكون الذاكرة غير كافية)."})
        finally:
            await uploaded.close()

    successful = [item for item in results if "filename" in item]
    logger.info("Batch finished | success=%s | failed=%s", len(successful), len(results) - len(successful))
    return {"results": results, "success_count": len(successful),
            "failed_count": len(results) - len(successful), "zip_url": None}


class ZipRequest(BaseModel):
    filenames: list[str]


@app.post("/api/create-zip")
async def create_results_zip(payload: ZipRequest):
    if not payload.filenames:
        raise HTTPException(400, "لا توجد صور لإنشاء ملف ZIP.")
    paths = [_safe_output(name) for name in payload.filenames]
    if any(path.suffix.lower() != ".png" for path in paths):
        raise HTTPException(400, "يمكن ضغط صور PNG فقط.")
    zip_name, zip_path = await run_in_threadpool(create_zip, paths)
    logger.info("ZIP created | files=%s | name=%s", len(paths), zip_name)
    return FileResponse(
        zip_path, media_type="application/zip", filename="ImageStudio_Results.zip",
        background=BackgroundTask(zip_path.unlink, missing_ok=True),
    )


def _safe_output(filename: str) -> Path:
    if Path(filename).name != filename or not filename:
        raise HTTPException(400, "اسم الملف غير صالح.")
    path = OUTPUT_DIR / filename
    if not path.is_file():
        raise HTTPException(404, "الملف غير موجود.")
    return path


@app.get("/api/preview/{filename}")
async def preview(filename: str):
    path = _safe_output(filename)
    if path.suffix.lower() != ".png":
        raise HTTPException(400, "صيغة غير مدعومة.")
    thumb = thumbnail_path(path)
    if thumb.is_file():
        return FileResponse(thumb, media_type="image/webp")
    return FileResponse(path, media_type="image/png")


@app.get("/api/download/{filename}")
async def download(filename: str):
    path = _safe_output(filename)
    return FileResponse(path, media_type="application/octet-stream", filename=download_name(path.name))


@app.get("/api/download-zip/{filename}")
async def download_zip(filename: str):
    path = _safe_output(filename)
    if path.suffix.lower() != ".zip":
        raise HTTPException(400, "صيغة غير مدعومة.")
    return FileResponse(path, media_type="application/zip", filename=path.name)
