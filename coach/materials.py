import csv
import io
import re
import unicodedata
import uuid
from collections import Counter
from pathlib import Path

from PIL import Image, ImageOps
from pypdf import PdfReader

from . import model
from .common import COURSES, Problem, now

MAX_BYTES = 3 * 1024 * 1024
MAX_TEXT = 160000


def terms(text):
    text = unicodedata.normalize("NFKC", text.lower())
    out = re.findall(r"[a-z0-9]+", text)
    for run in re.findall(r"[\u3400-\u9fff]+", text):
        out.extend(run[i : i + 2] for i in range(len(run) - 1))
        if len(run) == 1:
            out.append(run)
    return out


def parse(file, sid):
    name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1][:140]
    ext = Path(name).suffix.lower()
    blob = file.read(MAX_BYTES + 1)
    if not blob or len(blob) > MAX_BYTES:
        raise Problem("請上傳大於零且不超過 3 MiB 的教材。", 413)
    sections = []
    try:
        if ext == ".pdf":
            if not blob.startswith(b"%PDF-"):
                raise Problem("檔案缺少 PDF 標頭。")
            pdf = PdfReader(
                io.BytesIO(blob),
                root_object_recovery_limit=500,
                xref_stream_maximum_entries=50_000,
            )
            if pdf.is_encrypted or len(pdf.pages) > 60:
                raise Problem("僅支援未加密、最多 60 頁的文字層 PDF。")
            total = 0
            for n, page in enumerate(pdf.pages, 1):
                body = (page.extract_text() or "").strip()
                total += len(body)
                if total > MAX_TEXT:
                    raise Problem("教材文字過長，請分割上傳。")
                if body:
                    sections.append((f"第 {n} 頁", body))
            if not sections:
                raise Problem("找不到 PDF 文字層。掃描文件請先在本機進行 OCR。", 422)
        elif ext in {".txt", ".csv"}:
            raw = blob.decode("utf-8-sig")
            if len(raw) > MAX_TEXT or any(
                ord(c) < 32 and c not in "\r\n\t" for c in raw
            ):
                raise Problem("請提供不含控制字元、16 萬字以內的 UTF-8 文字。")
            if ext == ".csv":
                for n, row in enumerate(csv.reader(io.StringIO(raw), strict=True), 1):
                    if any(cell.strip() for cell in row):
                        sections.append((f"第 {n} 筆", " ｜ ".join(row)))
            else:
                sections = [
                    (f"第 {n} 段", p.strip())
                    for n, p in enumerate(raw.splitlines(), 1)
                    if p.strip()
                ]
        elif ext in {".png", ".jpg", ".jpeg"}:
            with Image.open(io.BytesIO(blob)) as src:
                expected = "PNG" if ext == ".png" else "JPEG"
                if src.format != expected or src.width * src.height > 12000000:
                    raise Problem("圖片格式不符或超過 1,200 萬畫素。")
                src.load()
                img = ImageOps.exif_transpose(src).convert("RGB")
                img.thumbnail((1600, 1600))
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=85)
            if not model.live():
                raise Problem(
                    "圖片理解需要 Live AI 與支援圖片輸入的模型。展示模式可上傳文字教材。",
                    422,
                )
            result = model.generate(
                sid,
                "摘錄可辨認的金融教材文字及圖表。看不清楚的數字請註明，禁止推測。",
                {"task": "圖片教材解析"},
                model.text_schema("description", 2400),
                buf.getvalue(),
            )
            sections = [("圖片 1（模型辨識，請核對原圖）", result["description"])]
        else:
            raise Problem("支援格式為 PDF、TXT、CSV、JPG、PNG。", 415)
    except Problem:
        raise
    except Exception:  # noqa: BLE001 -- parser-specific failures share one safe user message
        raise Problem("解析失敗，請確認檔案格式、文字編碼或檔案完整性。", 422) from None
    if not sections or sum(len(s) for _, s in sections) > MAX_TEXT:
        raise Problem("教材沒有可用文字，或超過 16 萬字。", 422)
    did = uuid.uuid4().hex
    chunks: list[dict] = []
    for place, content in sections:
        for offset in range(0, len(content), 600):
            part = content[offset : offset + 600]
            if len(chunks) >= 600:
                raise Problem("教材超過 600 個片段，請分割後上傳。")
            chunks.append(
                {
                    "documentId": did,
                    "chunkId": f"{did}-{len(chunks) + 1}",
                    "name": name,
                    "location": place,
                    "text": part,
                }
            )
    return {
        "id": did,
        "name": name,
        "at": now(),
        "status": "已解析",
        "chunks": chunks,
        "topic": False,
        "index": {c["chunkId"]: dict(Counter(terms(c["text"]))) for c in chunks},
    }


def retrieve(doc, query):
    keys = set(terms(query))
    scores = []
    for chunk in doc["chunks"]:
        freq = doc["index"][chunk["chunkId"]]
        score = sum(min(3, freq.get(key, 0)) for key in keys)
        if score:
            scores.append((score, chunk))
    hits = [c for _, c in sorted(scores, key=lambda pair: -pair[0])[:3]]
    return hits, f"命中 {len(hits)} 個來源片段"


def courses(state):
    result = dict(COURSES)
    for doc in state["documents"].values():
        if doc["topic"]:
            key = "doc-" + doc["id"]
            result[key] = {
                **COURSES["sources"],
                "id": key,
                "title": doc["name"],
                "goal": "引用原文，說明一項可查證的主張。",
                "lesson": doc["chunks"][0]["text"],
                "case": "閱讀選取教材的第一個片段，再核對段落位置。",
                "question": "這份教材中哪項主張可以回到原文查證？",
            }
    return result
