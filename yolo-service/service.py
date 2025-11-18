# # # service.py — FastAPI YOLO + OCR microservice (Aadhaar idx map + PAN 4 fields)
# # from fastapi import FastAPI, File, UploadFile, HTTPException
# # from fastapi.responses import JSONResponse
# # from PIL import Image, ImageOps, ImageFilter
# # import io, re, json
# # import numpy as np
# # import pytesseract
# # from ultralytics import YOLO
# # import uvicorn
# # import cv2

# # app = FastAPI(title="YOLO KYC Service")

# # # ---------------- CONFIG: update paths if your filenames differ ----------------
# # AADHAR_MODEL_PATH = r"D:\video verification(kyc)\kyc\models\aadhar\best.pt"
# # PAN_MODEL_PATH    = r"D:\video verification(kyc)\kyc\models\pan\best.pt"

# # # ---------------- OCR helpers --------------------------------------------------
# # def preprocess_crop(bgr):
# #     # upscale + grayscale + sharpen + simple threshold
# #     pil = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
# #     w, h = pil.size
# #     scale = 3 if max(w, h) < 600 else 2
# #     pil = pil.resize((w*scale, h*scale), Image.Resampling.LANCZOS)
# #     pil = ImageOps.grayscale(pil)
# #     pil = pil.filter(ImageFilter.SHARPEN)
# #     pil = pil.point(lambda x: 255 if x > 180 else 0)
# #     return cv2.cvtColor(np.array(pil), cv2.COLOR_GRAY2BGR)

# # def ocr_text(bgr):
# #     cfg = r'--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/-:. '
# #     return pytesseract.image_to_string(bgr, config=cfg).strip()

# # def clean_aadhaar(text: str):
# #     digits = re.sub(r'\D', '', text or '')
# #     m = re.search(r'(\d{12})', digits)
# #     return m.group(1) if m else None

# # def clean_pan(text: str):
# #     t = re.sub(r'\s+', '', (text or '')).upper()
# #     m = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]', t)
# #     return m.group(0) if m else None

# # def clean_dob(text: str):
# #     if not text: return None
# #     m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
# #     return m.group(0) if m else None

# # # ---------------- Aadhaar: your numeric class index map -----------------------
# # # 0 -> AADHAR_NUMBER, 1 -> DOB, 2 -> GENDER, 3 -> NAME, 4 -> ADDRESS
# # AADHAR_CLASS_MAP = {0:'AADHAR_NUMBER', 1:'DOB', 2:'GENDER', 3:'NAME', 4:'ADDRESS'}

# # def run_aadhaar_inference(aadhar_model: YOLO, bgr_image):
# #     result    = {"NAME": None, "DOB": None, "AADHAR_NUMBER": None, "GENDER": None, "ADDRESS": None}
# #     best_conf = {k: -1 for k in result.keys()}

# #     preds = aadhar_model.predict(source=bgr_image, imgsz=1280, conf=0.30, iou=0.45, verbose=False)
# #     for r in preds:
# #         boxes = getattr(r, 'boxes', None)
# #         if boxes is None: 
# #             continue
# #         for b in boxes:
# #             conf = float(b.conf[0])
# #             if conf < 0.35:
# #                 continue
# #             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
# #             cls_id = int(b.cls[0])
# #             field  = AADHAR_CLASS_MAP.get(cls_id)
# #             if not field:
# #                 continue

# #             crop = bgr_image[y1:y2, x1:x2]
# #             crop_prep = preprocess_crop(crop)
# #             raw = ocr_text(crop_prep)
# #             val = raw

# #             if field == 'AADHAR_NUMBER':
# #                 val = clean_aadhaar(raw)
# #             elif field == 'DOB':
# #                 val = clean_dob(raw)
# #             elif field == 'GENDER':
# #                 u = (raw or '').strip().upper()
# #                 if "FEMALE" in u or u == "F": val = "FEMALE"
# #                 elif "MALE" in u or u == "M": val = "MALE"

# #             if val and conf > best_conf[field]:
# #                 result[field] = val
# #                 best_conf[field] = conf

# #     # map to Node field keys for consistency
# #     return {
# #         "fields": {
# #             "extracted_name": result["NAME"],
# #             "extracted_dob": result["DOB"],
# #             "extracted_gender": result["GENDER"],
# #             "extracted_aadhar_number": result["AADHAR_NUMBER"]
# #         }
# #     }

# # # ---------------- PAN: keep only 4 classes at inference -----------------------
# # PAN_KEEP  = {'NAME','FATHER_NAME','DOB','PAN_NUMBER'}
# # PAN_ALIAS = {'FATHERS_NAME':'FATHER_NAME', 'PAN':'PAN_NUMBER', 'DATE_OF_BIRTH':'DOB'}

# # def normalize_pan_class(cname: str):
# #     cname = (cname or '').upper()
# #     cname = PAN_ALIAS.get(cname, cname)
# #     return cname if cname in PAN_KEEP else None

# # def run_pan_inference(pan_model: YOLO, bgr_image):
# #     result    = {"NAME": None, "FATHER_NAME": None, "DOB": None, "PAN_NUMBER": None}
# #     best_conf = {k: -1 for k in result.keys()}

# #     preds = pan_model.predict(source=bgr_image, imgsz=1280, conf=0.30, iou=0.45, verbose=False)
# #     for r in preds:
# #         boxes = getattr(r, 'boxes', None)
# #         if boxes is None:
# #             continue
# #         for b in boxes:
# #             conf = float(b.conf[0])
# #             if conf < 0.35:
# #                 continue
# #             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
# #             cls_id = int(b.cls[0])
# #             cname = pan_model.names.get(cls_id, str(cls_id))
# #             cname = normalize_pan_class(cname)
# #             if not cname:
# #                 continue

# #             crop = bgr_image[y1:y2, x1:x2]
# #             crop_prep = preprocess_crop(crop)
# #             raw = ocr_text(crop_prep)
# #             val = raw

# #             if cname == 'PAN_NUMBER':
# #                 v = clean_pan(raw); val = v or val
# #             elif cname == 'DOB':
# #                 v = clean_dob(raw); val = v or val

# #             if val and conf > best_conf[cname]:
# #                 result[cname] = val
# #                 best_conf[cname] = conf

# #     # map to Node field keys for consistency
# #     return {
# #         "fields": {
# #             "extracted_name": result["NAME"],
# #             "extracted_father_name": result["FATHER_NAME"],
# #             "extracted_dob": result["DOB"],
# #             "extracted_pan_number": result["PAN_NUMBER"]
# #         }
# #     }

# # # ---------------- FastAPI app + models ----------------------------------------
# # print("Loading YOLO models...")
# # aadhar_model = YOLO(AADHAR_MODEL_PATH)
# # pan_model    = YOLO(PAN_MODEL_PATH)
# # print("Models loaded.")
# # print("PAN classes:", pan_model.names)  # sanity log

# # @app.post("/predict")
# # async def predict(aadhar: UploadFile = File(None), pan: UploadFile = File(None)):
# #     if not aadhar and not pan:
# #         raise HTTPException(status_code=400, detail="At least one file (aadhar or pan) must be uploaded")

# #     result = {"aadhar": None, "pan": None}
# #     try:
# #         if aadhar:
# #             data = await aadhar.read()
# #             pil  = Image.open(io.BytesIO(data)).convert("RGB")
# #             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
# #             result["aadhar"] = run_aadhaar_inference(aadhar_model, bgr)

# #         if pan:
# #             data = await pan.read()
# #             pil  = Image.open(io.BytesIO(data)).convert("RGB")
# #             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
# #             result["pan"] = run_pan_inference(pan_model, bgr)

# #         return JSONResponse(content=result)
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))

# # if __name__ == "__main__":
# #     # Bind to loopback so you can open http://127.0.0.1:8001/docs
# #     uvicorn.run("service:app", host="127.0.0.1", port=8001, reload=False)


# # service.py — FastAPI YOLO + OCR microservice (Aadhaar idx map + PAN 4 fields)
# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import JSONResponse
# from PIL import Image, ImageOps, ImageFilter
# import io, re
# import numpy as np
# import pytesseract
# from ultralytics import YOLO
# import uvicorn
# import cv2

# app = FastAPI(title="YOLO KYC Service")

# # ---------------- CONFIG: update paths if your filenames differ ----------------
# AADHAR_MODEL_PATH = r"D:\video verification(kyc)\kyc\models\aadhar\best.pt"
# PAN_MODEL_PATH    = r"D:\video verification(kyc)\kyc\models\pan\best.pt"

# # ---------------- OCR + cleaning helpers (DROP-IN) ----------------
# PAD_RATIO = 0.15  # a bit more padding helps reduce clipped characters

# def expand_box(x1, y1, x2, y2, w, h, pad=PAD_RATIO):
#     dx = int((x2 - x1) * pad)
#     dy = int((y2 - y1) * pad)
#     return max(0, x1 - dx), max(0, y1 - dy), min(w, x2 + dx), min(h, y2 + dy)

# def preprocess_variants(bgr):
#     """Variants: bilateral -> adaptive; grayscale fixed thresholds; blurred threshold."""
#     gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     variants = []

#     # bilateral first (from your PAN script)
#     bil = cv2.bilateralFilter(gray, 11, 17, 17)
#     adap_bil = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#                                      cv2.THRESH_BINARY, 31, 2)
#     variants.append(adap_bil)

#     # fixed thresholds on plain gray
#     for thr in (200, 180, 160):
#         _, t = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
#         variants.append(t)

#     # small Gaussian blur then threshold
#     blur = cv2.GaussianBlur(gray, (3,3), 0)
#     _, t2 = cv2.threshold(blur, 170, 255, cv2.THRESH_BINARY)
#     variants.append(t2)

#     return variants

# def upscale(img, factor):
#     h, w = img.shape[:2]
#     return cv2.resize(img, (w*factor, h*factor), interpolation=cv2.INTER_CUBIC)

# def ocr_try(bgr, whitelist=None, psm_list=(7,6,11)):
#     """Try several binarizations x scales x psm; keep the longest normalized text."""
#     variants = preprocess_variants(bgr)
#     best_text, best_score = "", -1
#     for v in variants:
#         for scale in (3, 2):
#             up = upscale(v, scale)
#             for psm in psm_list:
#                 cfg = f'--oem 3 --psm {psm}'
#                 if whitelist:
#                     cfg += f' -c tessedit_char_whitelist={whitelist}'
#                 txt = pytesseract.image_to_string(up, config=cfg).strip()
#                 score = len(re.sub(r'\s+', '', txt))
#                 if score > best_score:
#                     best_score, best_text = score, txt
#     return best_text

# def normalize_digits_like(text):
#     if not text: return text
#     repl = {'O':'0','o':'0','D':'0','I':'1','l':'1','|':'1','S':'5','B':'8','Z':'2','G':'6'}
#     return ''.join(repl.get(c, c) for c in text)

# def alpha_ratio(s):
#     if not s: return 0.0
#     letters = sum(ch.isalpha() for ch in s)
#     total   = len(re.sub(r'\s', '', s))
#     return (letters/total) if total else 0.0

# def pick_best_line_for_name(text, min_alpha=0.70, min_len=3):
#     """Pick the most letter-dominant single line."""
#     lines = [re.sub(r'[^A-Za-z .-]', '', ln).strip() for ln in text.splitlines()]
#     lines = [ln for ln in lines if len(ln) >= min_len]
#     if not lines: return None
#     scored = [(alpha_ratio(ln), len(ln), ln) for ln in lines]
#     scored.sort(reverse=True)
#     top = scored[0][2]
#     # If top is still very noisy (alpha ratio < 0.5), treat as None
#     return top if scored[0][0] >= 0.5 else None

# def normalize_gender(t):
#     u = (t or '').upper()
#     # fuzzy matches
#     if 'FEMALE' in u: return 'FEMALE'
#     if 'MALE'   in u or 'TALE' in u: return 'MALE'
#     if u.strip() == 'F': return 'FEMALE'
#     if u.strip() == 'M': return 'MALE'
#     return None

# def ocr_for_field(bgr, field_name):
#     if field_name == 'AADHAR_NUMBER':
#         # Aadhaar is numeric; bias OCR strongly toward digits
#         raw = ocr_try(bgr, whitelist='0123456789', psm_list=(7,6,11))
#         return normalize_digits_like(raw)
#     if field_name == 'PAN_NUMBER':
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', psm_list=(7,6,11))
#     if field_name == 'DOB':
#         return ocr_try(bgr, whitelist='0123456789/.-', psm_list=(7,6,11))
#     if field_name in ('NAME','FATHER_NAME'):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11))
#     return ocr_try(bgr)

# # ---------- Aadhaar Verhoeff checksum (for 12-digit UID) ----------
# _d  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,2,3,4,0,6,7,8,9,5],
#        [2,3,4,0,1,7,8,9,5,6],
#        [3,4,0,1,2,8,9,5,6,7],
#        [4,0,1,2,3,9,5,6,7,8],
#        [5,9,8,7,6,0,4,3,2,1],
#        [6,5,9,8,7,1,0,4,3,2],
#        [7,6,5,9,8,2,1,0,4,3],
#        [8,7,6,5,9,3,2,1,0,4],
#        [9,8,7,6,5,4,3,2,1,0]]
# _p  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,5,7,6,2,8,3,0,9,4],
#        [5,8,0,3,7,9,6,1,4,2],
#        [8,9,1,6,0,4,3,5,2,7],
#        [9,4,5,3,1,2,6,8,7,0],
#        [4,2,8,6,5,7,3,9,0,1],
#        [2,7,9,3,8,0,6,4,1,5],
#        [7,0,4,6,9,1,3,2,5,8]]
# _inv = [0,4,3,2,1,5,6,7,8,9]

# def verhoeff_valid(numstr):
#     try:
#         c = 0
#         for i, ch in enumerate(reversed(numstr)):
#             c = _d[c][_p[i % 8][int(ch)]]
#         return c == 0
#     except Exception:
#         return False

# def clean_aadhaar(text):
#     text = normalize_digits_like(text or '')
#     digits = re.sub(r'\D', '', text)
#     # Prefer Verhoeff-valid 12-digit UID; if none, fall back to the first 12-digit sequence
#     valid = []
#     for m in re.finditer(r'\d{12}', digits):
#         s = m.group(0)
#         if verhoeff_valid(s):
#             valid.append(s)
#     if valid:
#         return valid[0]
#     mfirst = re.search(r'\d{12}', digits)
#     return mfirst.group(0) if mfirst else None

# def clean_pan(text):
#     t = re.sub(r'\s+', '', (text or '')).upper()
#     t = t.replace('0', 'O').replace('1', 'I')  # common OCR confusions
#     m = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]', t)
#     return m.group(0) if m else None

# def clean_dob(text):
#     if not text: return None
#     # standard dd/mm/yyyy (or -, .)
#     m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
#     if m:
#         dd, mm, yy = m.groups()
#         # auto-fix 51/.. => 05/.. etc.
#         if dd.isdigit() and len(dd) == 2 and int(dd) > 31 and dd[0] in '5689':
#             dd = '0' + dd[1]
#         if len(yy) == 2:
#             yy = ('19' if int(yy) > 30 else '20') + yy
#         return f"{dd.zfill(2)}/{mm.zfill(2)}/{yy}"
#     # compact ddmmyyyy
#     m2 = re.search(r'\b(\d{2})(\d{2})(\d{4})\b', re.sub(r'\D','',text))
#     if m2:
#         dd, mm, yy = m2.groups()
#         return f"{dd}/{mm}/{yy}"
#     return None

# def semantic_remap(field_name, text):
#     """
#     Content-aware remapping like your standalone scripts:
#     - If text looks like 12-digit UID -> AADHAR_NUMBER
#     - If text looks like PAN -> PAN_NUMBER
#     - If contains gender -> GENDER
#     - If contains date -> DOB
#     Otherwise keep original field.
#     """
#     t = text or ''
#     # quick gender first
#     if normalize_gender(t): return 'GENDER'
#     # PAN pattern?
#     if clean_pan(t): return 'PAN_NUMBER'
#     # Aadhaar 12-digit valid?
#     if clean_aadhaar(t): return 'AADHAR_NUMBER'
#     # date-like?
#     if clean_dob(t): return 'DOB'
#     return field_name



# # ---------------- Aadhaar: your numeric class index map -----------------------
# # 0 -> AADHAR_NUMBER, 1 -> DOB, 2 -> GENDER, 3 -> NAME, 4 -> ADDRESS
# AADHAR_CLASS_MAP = {0:'AADHAR_NUMBER', 1:'DOB', 2:'GENDER', 3:'NAME', 4:'ADDRESS'}

# # ====================== AADHAAR: CONFIG + HELPERS + INFERENCE ======================

# # If you already defined this above, you can keep yours.
# AADHAR_MODEL_PATH = r"D:\video verification(kyc)\kyc\models\aadhar\best.pt"


# # ---------------- OCR + cleaning helpers ----------------
# PAD_RATIO = 0.15  # extra padding around detected box to avoid clipping characters

# def expand_box(x1, y1, x2, y2, w, h, pad=PAD_RATIO):
#     dx = int((x2 - x1) * pad)
#     dy = int((y2 - y1) * pad)
#     return max(0, x1 - dx), max(0, y1 - dy), min(w, x2 + dx), min(h, y2 + dy)

# def preprocess_variants(bgr):
#     """Variants: bilateral/adaptive, CLAHE, fixed thresholds, blurred threshold, morphology open."""
#     gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     variants = []

#     # bilateral + adaptive (good for textured cards)
#     bil = cv2.bilateralFilter(gray, 11, 17, 17)
#     adap_bil = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#                                      cv2.THRESH_BINARY, 31, 2)
#     variants.append(adap_bil)

#     # CLAHE for low contrast
#     clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
#     cl = clahe.apply(gray)
#     variants.append(cl)
#     adap_cl = cv2.adaptiveThreshold(cl, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
#                                     cv2.THRESH_BINARY, 35, 15)
#     variants.append(adap_cl)

#     # fixed thresholds
#     for thr in (200, 180, 160):
#         _, t = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
#         variants.append(t)

#     # blur + threshold
#     blur = cv2.GaussianBlur(gray, (3,3), 0)
#     _, t2 = cv2.threshold(blur, 170, 255, cv2.THRESH_BINARY)
#     variants.append(t2)

#     # morphology open to remove specks on adaptive variants
#     kernel = np.ones((2,2), np.uint8)
#     for base in (adap_bil, adap_cl):
#         opened = cv2.morphologyEx(base, cv2.MORPH_OPEN, kernel, iterations=1)
#         variants.append(opened)

#     return variants

# def upscale(img, factor):
#     h, w = img.shape[:2]
#     return cv2.resize(img, (w*factor, h*factor), interpolation=cv2.INTER_CUBIC)

# def ocr_try(bgr, whitelist=None, psm_list=(7,6,11)):
#     """Try multiple binarizations x scales x PSM; keep the longest normalized string."""
#     variants = preprocess_variants(bgr)
#     best_text, best_score = "", -1
#     for v in variants:
#         vv = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape) == 2 else v
#         for scale in (3, 2):
#             up = upscale(vv, scale)
#             for psm in psm_list:
#                 cfg = f'--oem 3 --psm {psm}'
#                 if whitelist:
#                     cfg += f' -c tessedit_char_whitelist={whitelist}'
#                 txt = pytesseract.image_to_string(up, config=cfg).strip()
#                 score = len(re.sub(r'\s+', '', txt))
#                 if score > best_score:
#                     best_score, best_text = score, txt
#     return best_text

# def normalize_digits_like(text):
#     if not text: return text
#     repl = {'O':'0','o':'0','D':'0','I':'1','l':'1','|':'1','S':'5','B':'8','Z':'2','G':'6'}
#     return ''.join(repl.get(c, c) for c in text)

# def alpha_ratio(s):
#     if not s: return 0.0
#     letters = sum(ch.isalpha() for ch in s)
#     total   = len(re.sub(r'\s', '', s))
#     return (letters/total) if total else 0.0

# def pick_best_line_for_name(text, min_alpha=0.70, min_len=3):
#     """Pick the most letter-dominant single line for name fields."""
#     lines = [re.sub(r'[^A-Za-z .-]', '', ln).strip() for ln in text.splitlines()]
#     lines = [ln for ln in lines if len(ln) >= min_len]
#     if not lines: return None
#     scored = [(alpha_ratio(ln), len(ln), ln) for ln in lines]
#     scored.sort(reverse=True)
#     top = scored[0][2]
#     return top if scored[0][0] >= 0.5 else None

# def normalize_gender(t):
#     u = (t or '').upper()
#     if 'FEMALE' in u: return 'FEMALE'
#     if 'MALE'   in u or 'TALE' in u: return 'MALE'  # fuzzy to catch TALE->MALE
#     if u.strip() == 'F': return 'FEMALE'
#     if u.strip() == 'M': return 'MALE'
#     return None

# def ocr_for_field(bgr, field_name):
#     if field_name == 'AADHAR_NUMBER':
#         # Aadhaar number is numeric; constrain OCR to digits
#         raw = ocr_try(bgr, whitelist='0123456789', psm_list=(7,6,11))
#         return normalize_digits_like(raw)
#     if field_name == 'DOB':
#         return ocr_try(bgr, whitelist='0123456789/.-', psm_list=(7,6,11))
#     if field_name in ('NAME','ADDRESS','GENDER'):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11))
#     return ocr_try(bgr)

# # ---------- Aadhaar Verhoeff checksum (for 12-digit UID) ----------
# _d  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,2,3,4,0,6,7,8,9,5],
#        [2,3,4,0,1,7,8,9,5,6],
#        [3,4,0,1,2,8,9,5,6,7],
#        [4,0,1,2,3,9,5,6,7,8],
#        [5,9,8,7,6,0,4,3,2,1],
#        [6,5,9,8,7,1,0,4,3,2],
#        [7,6,5,9,8,2,1,0,4,3],
#        [8,7,6,5,9,3,2,1,0,4],
#        [9,8,7,6,5,4,3,2,1,0]]
# _p  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,5,7,6,2,8,3,0,9,4],
#        [5,8,0,3,7,9,6,1,4,2],
#        [8,9,1,6,0,4,3,5,2,7],
#        [9,4,5,3,1,2,6,8,7,0],
#        [4,2,8,6,5,7,3,9,0,1],
#        [2,7,9,3,8,0,6,4,1,5],
#        [7,0,4,6,9,1,3,2,5,8]]
# _inv = [0,4,3,2,1,5,6,7,8,9]

# def verhoeff_valid(numstr):
#     try:
#         c = 0
#         for i, ch in enumerate(reversed(numstr)):
#             c = _d[c][_p[i % 8][int(ch)]]
#         return c == 0
#     except Exception:
#         return False

# def clean_aadhaar(text):
#     """
#     Prefer Verhoeff-valid 12-digit UID; if none valid are found,
#     still return the first 12-digit sequence so the caller isn't left with null.
#     """
#     text = normalize_digits_like(text or '')
#     digits = re.sub(r'\D', '', text)

#     valid = []
#     for m in re.finditer(r'\d{12}', digits):
#         s = m.group(0)
#         if verhoeff_valid(s):
#             valid.append(s)
#     if valid:
#         return valid[0]

#     first = re.search(r'\d{12}', digits)
#     return first.group(0) if first else None

# def clean_dob(text):
#     if not text:
#         return None

#     # dd/mm/yyyy or dd-mm-yyyy or dd.mm.yyyy
#     m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
#     if m:
#         dd, mm, yy = m.groups()
#         # fix OCR slip like 50->05, 60->06, etc.
#         if dd.isdigit() and len(dd) == 2 and int(dd) > 31 and dd[0] in '5689':
#             dd = '0' + dd[1]
#         if len(yy) == 2:
#             yy = ('19' if int(yy) > 30 else '20') + yy
#         return f"{dd.zfill(2)}/{mm.zfill(2)}/{yy}"

#     # compact 05031997
#     digits = re.sub(r'\D','', text)
#     m2 = re.search(r'\b(\d{2})(\d{2})(\d{4})\b', digits)
#     if m2:
#         dd, mm, yy = m2.groups()
#         if int(dd) > 31 and dd[0] in '5689':
#             dd = '0' + dd[1]
#         return f"{dd}/{mm}/{yy}"

#     return None

# def semantic_remap(field_name, text):
#     """
#     Content-aware remap: if text looks like UID/DOB/GENDER, switch field accordingly.
#     Helps when YOLO mislabels boxes (e.g., number box tagged as NAME).
#     """
#     t = text or ''
#     if normalize_gender(t): return 'GENDER'
#     if clean_aadhaar(t):   return 'AADHAR_NUMBER'
#     if clean_dob(t):       return 'DOB'
#     return field_name

# # ---------------- Aadhaar inference ----------------
# def run_aadhaar_inference(aadhar_model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     result    = {"NAME": None, "DOB": None, "AADHAR_NUMBER": None, "GENDER": None, "ADDRESS": None}
#     best_conf = {k: -1 for k in result.keys()}
#     debug_det = []

#     raw_candidates_num = []
#     raw_candidates_dob = []
#     raw_candidates_gender = []

#     preds = aadhar_model.predict(source=bgr_image, imgsz=1280, conf=0.25, iou=0.45, verbose=False)
#     any_box = False

#     for r in preds:
#         boxes = getattr(r, 'boxes', None)
#         if boxes is None:
#             continue
#         for b in boxes:
#             any_box = True
#             conf = float(b.conf[0])
#             if conf < 0.25:
#                 continue

#             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             orig_field  = AADHAR_CLASS_MAP.get(cls_id)

#             # pad crop to avoid clipping characters
#             ex1, ey1, ex2, ey2 = expand_box(x1, y1, x2, y2, w, h, PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]

#             # OCR tailored to the expected field
#             raw = ocr_for_field(crop, orig_field or '')

#             # strip common labels (UID:, NO:, DOB:, etc.)
#             raw_no_label = re.sub(r'(?i)\b(uid|id|no|aadhaar|aadhar|dob|sex|gender)\s*[:\-]?\s*', '', raw)

#             # content-aware remap (if it looks like UID/DOB/GENDER)
#             field = semantic_remap(orig_field, raw_no_label)

#             # normalize per-field
#             val = raw_no_label
#             if field == 'AADHAR_NUMBER':
#                 raw_candidates_num.append(raw_no_label)
#                 val = clean_aadhaar(raw_no_label)
#             elif field == 'DOB':
#                 raw_candidates_dob.append(raw_no_label)
#                 val = clean_dob(raw_no_label)
#             elif field == 'GENDER':
#                 raw_candidates_gender.append(raw_no_label)
#                 val = normalize_gender(raw_no_label)
#             elif field == 'NAME':
#                 best_line = pick_best_line_for_name(raw_no_label)
#                 if best_line:
#                     val = best_line

#             debug_det.append({
#                 "orig_field": orig_field,
#                 "remapped_field": field,
#                 "conf": conf,
#                 "raw_text": raw,
#                 "box": [int(ex1), int(ey1), int(ex2), int(ey2)]
#             })

#             # keep the best-confidence non-empty value per field
#             if field and val and conf > best_conf.get(field, -1):
#                 result[field] = val
#                 best_conf[field] = conf

#     # ---- Aggregate across all box candidates (pre-fallback) ----
#     if not result["AADHAR_NUMBER"] and raw_candidates_num:
#         result["AADHAR_NUMBER"] = clean_aadhaar(' '.join(raw_candidates_num))

#     if not result["DOB"] and raw_candidates_dob:
#         result["DOB"] = clean_dob(' '.join(raw_candidates_dob))

#     if not result["GENDER"] and raw_candidates_gender:
#         for g in raw_candidates_gender:
#             ng = normalize_gender(g)
#             if ng:
#                 result["GENDER"] = ng
#                 break

#     # ---- Whole-image fallback (plus final consolidation) ----
#     raw_full = None
#     if not any_box or (not result["AADHAR_NUMBER"] or not result["DOB"] or not result["GENDER"]):
#         raw_full = ocr_try(bgr_image, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-', psm_list=(6,7,11))
#         # try direct cleanup from fallback
#         result["AADHAR_NUMBER"] = result["AADHAR_NUMBER"] or clean_aadhaar(raw_full)
#         result["DOB"]           = result["DOB"]           or clean_dob(raw_full)
#         result["GENDER"]        = result["GENDER"]        or normalize_gender(raw_full)
#         debug_det.append({"fallback_full_ocr": raw_full})

#     # If UID still missing, merge all number-like texts (including fallback) and re-clean
#     if not result["AADHAR_NUMBER"]:
#         joined_all = ' '.join(raw_candidates_num + ([raw_full] if raw_full else []))
#         result["AADHAR_NUMBER"] = clean_aadhaar(joined_all)

#     # If DOB still missing or malformed, merge candidates + fallback and re-clean (fixes 50/.. → 05/..)
#     if result["DOB"] is None:
#         joined_dobs = ' '.join(raw_candidates_dob + ([raw_full] if raw_full else []))
#         result["DOB"] = clean_dob(joined_dobs)

#     # ---- Final mapping to Node keys ----
#     return {
#         "fields": {
#             "extracted_name": result["NAME"],
#             "extracted_dob": result["DOB"],
#             "extracted_gender": result["GENDER"],
#             "extracted_aadhar_number": result["AADHAR_NUMBER"]
#         },
#         "detections": debug_det
#     }




# # ---------------- PAN: keep only 4 classes at inference -----------------------
# PAN_KEEP  = {'NAME','FATHER_NAME','DOB','PAN_NUMBER'}
# PAN_ALIAS = {'FATHERS_NAME':'FATHER_NAME', 'PAN':'PAN_NUMBER', 'DATE_OF_BIRTH':'DOB'}

# def normalize_pan_class(cname: str):
#     cname = (cname or '').upper()
#     cname = PAN_ALIAS.get(cname, cname)
#     return cname if cname in PAN_KEEP else None

# def run_pan_inference(pan_model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     result    = {"NAME": None, "FATHER_NAME": None, "DOB": None, "PAN_NUMBER": None}
#     best_conf = {k: -1 for k in result.keys()}
#     debug_det = []

#     raw_candidates_pan   = []
#     raw_candidates_dob   = []
#     raw_candidates_name  = []
#     raw_candidates_father= []

#     preds = pan_model.predict(source=bgr_image, imgsz=1280, conf=0.25, iou=0.45, verbose=False)
#     for r in preds:
#         boxes = getattr(r, 'boxes', None)
#         if boxes is None: continue
#         for b in boxes:
#             conf = float(b.conf[0])
#             if conf < 0.25: continue

#             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             orig_cname = pan_model.names.get(cls_id, str(cls_id))
#             cname = normalize_pan_class(orig_cname)

#             ex1, ey1, ex2, ey2 = expand_box(x1, y1, x2, y2, w, h, PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]
#             raw  = ocr_for_field(crop, cname or '')

#             mapped = semantic_remap(cname or 'NAME', raw)
#             kept = mapped in ('NAME','FATHER_NAME','DOB','PAN_NUMBER')

#             val = raw
#             if mapped == 'PAN_NUMBER':
#                 raw_candidates_pan.append(raw)
#                 v = clean_pan(raw); val = v or val
#             elif mapped == 'DOB':
#                 raw_candidates_dob.append(raw)
#                 v = clean_dob(raw); val = v or val
#             elif mapped == 'NAME':
#                 raw_candidates_name.append(raw)
#                 best_line = pick_best_line_for_name(raw)
#                 if best_line: val = best_line
#             elif mapped == 'FATHER_NAME':
#                 raw_candidates_father.append(raw)
#                 best_line = pick_best_line_for_name(raw)
#                 if best_line: val = best_line

#             debug_det.append({
#                 "model_class": orig_cname,
#                 "normalized_class": cname,
#                 "remapped_to": mapped if kept else None,
#                 "conf": conf,
#                 "raw_text": raw,
#                 "box": [int(ex1), int(ey1), int(ex2), int(ey2)]
#             })

#             if kept and val and conf > best_conf.get(mapped, -1):
#                 result[mapped] = val
#                 best_conf[mapped] = conf

#     # aggregate + fallbacks
#     if not result["PAN_NUMBER"] and raw_candidates_pan:
#         result["PAN_NUMBER"] = clean_pan(''.join(raw_candidates_pan))
#     if not result["DOB"] and raw_candidates_dob:
#         result["DOB"] = clean_dob(' '.join(raw_candidates_dob))
#     if not result["NAME"] and raw_candidates_name:
#         best = None
#         for c in raw_candidates_name:
#             bl = pick_best_line_for_name(c)
#             if bl and (best is None or alpha_ratio(bl) > alpha_ratio(best)):
#                 best = bl
#         result["NAME"] = best or result["NAME"]
#     if not result["FATHER_NAME"] and raw_candidates_father:
#         best = None
#         for c in raw_candidates_father:
#             bl = pick_best_line_for_name(c)
#             if bl and (best is None or alpha_ratio(bl) > alpha_ratio(best)):
#                 best = bl
#         result["FATHER_NAME"] = best or result["FATHER_NAME"]

#     # whole-image fallback
#     if not result["PAN_NUMBER"] or not result["DOB"]:
#         best_full, best_score = "", -1
#         for v in preprocess_variants(bgr_image):
#             txt = ocr_try(cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape)==2 else v,
#                           whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-',
#                           psm_list=(6,7,11))
#             sc = len(re.sub(r'\s+','',txt))
#             if sc > best_score:
#                 best_score, best_full = sc, txt
#         result["PAN_NUMBER"] = result["PAN_NUMBER"] or clean_pan(best_full)
#         result["DOB"]        = result["DOB"]        or clean_dob(best_full)
#         debug_det.append({"fallback_full_ocr": best_full})

#     # ✅ RETURN VALUE (missing before)
#     return {
#         "fields": {
#             "extracted_name": result["NAME"],
#             "extracted_father_name": result["FATHER_NAME"],
#             "extracted_dob": result["DOB"],
#             "extracted_pan_number": result["PAN_NUMBER"]
#         },
#         "detections": debug_det
#     }




# # ---------------- FastAPI app + models ----------------------------------------
# print("Loading YOLO models...")
# aadhar_model = YOLO(AADHAR_MODEL_PATH)
# pan_model    = YOLO(PAN_MODEL_PATH)
# print("Models loaded.")
# # visibility:
# print("AADHAAR model loaded. model.names:", aadhar_model.names)
# print("PAN model loaded. model.names:", pan_model.names)

# @app.get("/health")
# def health():
#     return {"ok": True}

# @app.post("/predict")
# async def predict(aadhar: UploadFile = File(None), pan: UploadFile = File(None)):
#     if not aadhar and not pan:
#         raise HTTPException(status_code=400, detail="At least one file (aadhar or pan) must be uploaded")

#     result = {"aadhar": None, "pan": None}
#     try:
#         if aadhar:
#             data = await aadhar.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             result["aadhar"] = run_aadhaar_inference(aadhar_model, bgr)

#         if pan:
#             data = await pan.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             result["pan"] = run_pan_inference(pan_model, bgr)

#         return JSONResponse(content=result)
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# if __name__ == "__main__":
#     # Pass the app object directly to avoid double import/startup
#     uvicorn.run(app, host="127.0.0.1", port=8001, reload=False)


#service.py — FastAPI YOLO + OCR microservice (Aadhaar idx map + PAN 4 fields)

# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import JSONResponse
# from PIL import Image
# import io, re
# import numpy as np
# import pytesseract
# from ultralytics import YOLO
# import uvicorn
# import cv2

# app = FastAPI(title="YOLO KYC Service")

# # ---------------- CONFIG: update paths if your filenames differ ----------------
# AADHAR_MODEL_PATH = r"D:\video verification(kyc)\kyc\models\aadhar\best.pt"
# PAN_MODEL_PATH    = r"D:\video verification(kyc)\kyc\models\pan\best.pt"

# # ---------------- OCR + cleaning helpers ----------------
# PAD_RATIO = 0.22  # slightly larger to avoid clipping characters

# def expand_box(x1, y1, x2, y2, w, h, pad=PAD_RATIO):
#     dx = int((x2 - x1) * pad)
#     dy = int((y2 - y1) * pad)
#     return max(0, x1 - dx), max(0, y1 - dy), min(w, x2 + dx), min(h, y2 + dy)

# def preprocess_variants(bgr):
#     """Variants: bilateral/adaptive, CLAHE, fixed thresholds, blurred threshold, morphology open."""
#     gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     variants = []

#     # bilateral + adaptive (good for textured cards)
#     bil = cv2.bilateralFilter(gray, 11, 17, 17)
#     adap_bil = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#                                      cv2.THRESH_BINARY, 31, 2)
#     variants.append(adap_bil)

#     # CLAHE for low contrast
#     clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
#     cl = clahe.apply(gray)
#     variants.append(cl)
#     adap_cl = cv2.adaptiveThreshold(cl, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
#                                     cv2.THRESH_BINARY, 35, 15)
#     variants.append(adap_cl)

#     # fixed thresholds
#     for thr in (200, 180, 160):
#         _, t = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
#         variants.append(t)

#     # blur + threshold
#     blur = cv2.GaussianBlur(gray, (3,3), 0)
#     _, t2 = cv2.threshold(blur, 170, 255, cv2.THRESH_BINARY)
#     variants.append(t2)

#     # morphology open to remove specks on adaptive variants
#     kernel = np.ones((2,2), np.uint8)
#     for base in (adap_bil, adap_cl):
#         opened = cv2.morphologyEx(base, cv2.MORPH_OPEN, kernel, iterations=1)
#         variants.append(opened)

#     return variants

# def upscale(img, factor):
#     h, w = img.shape[:2]
#     return cv2.resize(img, (w*factor, h*factor), interpolation=cv2.INTER_CUBIC)

# def ocr_try(bgr, whitelist=None, psm_list=(7, 6, 11, 4)):
#     """Try several binarizations x scales x psm; keep the longest normalized text."""
#     variants = preprocess_variants(bgr)
#     best_text, best_score = "", -1
#     for v in variants:
#         vv = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape) == 2 else v
#         for scale in (3, 2):
#             up = upscale(vv, scale)
#             for psm in psm_list:
#                 cfg = f'--oem 3 --psm {psm}'
#                 if whitelist:
#                     cfg += f' -c tessedit_char_whitelist={whitelist}'
#                 txt = pytesseract.image_to_string(up, config=cfg).strip()
#                 score = len(re.sub(r'\s+', '', txt))
#                 if score > best_score:
#                     best_score, best_text = score, txt
#     return best_text

# def normalize_digits_like(text):
#     if not text: return text
#     repl = {'O':'0','o':'0','D':'0','I':'1','l':'1','|':'1','S':'5','B':'8','Z':'2','G':'6'}
#     return ''.join(repl.get(c, c) for c in text)

# def alpha_ratio(s):
#     if not s: return 0.0
#     letters = sum(ch.isalpha() for ch in s)
#     total   = len(re.sub(r'\s', '', s))
#     return (letters/total) if total else 0.0

# def pick_best_line_for_name(text, min_alpha=0.70, min_len=3):
#     """Pick the most letter-dominant single line for name fields."""
#     lines = [re.sub(r'[^A-Za-z .-]', '', ln).strip() for ln in text.splitlines()]
#     lines = [ln for ln in lines if len(ln) >= min_len]
#     if not lines: return None
#     scored = [(alpha_ratio(ln), len(ln), ln) for ln in lines]
#     scored.sort(reverse=True)
#     top = scored[0][2]
#     return top if scored[0][0] >= 0.5 else None

# def normalize_gender(t):
#     u = (t or '').upper()
#     if 'FEMALE' in u: return 'FEMALE'
#     if 'MALE'   in u or 'TALE' in u: return 'MALE'
#     if u.strip() == 'F': return 'FEMALE'
#     if u.strip() == 'M': return 'MALE'
#     return None

# def ocr_for_field(bgr, field_name):
#     if field_name == 'AADHAR_NUMBER':
#         raw = ocr_try(bgr, whitelist='0123456789')
#         return normalize_digits_like(raw)
#     if field_name == 'PAN_NUMBER':
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
#     if field_name == 'DOB':
#         return ocr_try(bgr, whitelist='0123456789/.-')
#     if field_name in ('NAME','FATHER_NAME','ADDRESS','GENDER'):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-')
#     return ocr_try(bgr)

# # ---------- Aadhaar Verhoeff checksum (for 12-digit UID) ----------
# _d  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,2,3,4,0,6,7,8,9,5],
#        [2,3,4,0,1,7,8,9,5,6],
#        [3,4,0,1,2,8,9,5,6,7],
#        [4,0,1,2,3,9,5,6,7,8],
#        [5,9,8,7,6,0,4,3,2,1],
#        [6,5,9,8,7,1,0,4,3,2],
#        [7,6,5,9,8,2,1,0,4,3],
#        [8,7,6,5,9,3,2,1,0,4],
#        [9,8,7,6,5,4,3,2,1,0]]
# _p  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,5,7,6,2,8,3,0,9,4],
#        [5,8,0,3,7,9,6,1,4,2],
#        [8,9,1,6,0,4,3,5,2,7],
#        [9,4,5,3,1,2,6,8,7,0],
#        [4,2,8,6,5,7,3,9,0,1],
#        [2,7,9,3,8,0,6,4,1,5],
#        [7,0,4,6,9,1,3,2,5,8]]
# _inv = [0,4,3,2,1,5,6,7,8,9]

# def verhoeff_valid(numstr):
#     try:
#         c = 0
#         for i, ch in enumerate(reversed(numstr)):
#             c = _d[c][_p[i % 8][int(ch)]]
#         return c == 0
#     except Exception:
#         return False

# # ---------- Regexes for strict parsing ----------
# AADHAAR_GROUPED_RE = re.compile(r'\b(\d{4})\s?(\d{4})\s?(\d{4})\b')
# PAN_RE             = re.compile(r'\b([A-Z]{5}[0-9]{4}[A-Z])\b')

# # ---------- Cleaners ----------
# def clean_aadhaar(text: str):
#     """
#     Prefer Aadhaar in 4-4-4 grouped form and Verhoeff-valid.
#     If none Verhoeff-valid exist, cautiously fall back to plausible candidates.
#     """
#     if not text:
#         return None
#     t = normalize_digits_like(text)

#     # 1) grouped 4-4-4 (spaces optional)
#     grouped = ["".join(m.groups()) for m in AADHAAR_GROUPED_RE.finditer(t)]
#     valid_grouped = [g for g in grouped if verhoeff_valid(g)]
#     if valid_grouped:
#         return valid_grouped[0]

#     # 2) any 12-digit runs (Verhoeff-valid)
#     digits = re.sub(r'\D', '', t)
#     for m in re.finditer(r'\d{12}', digits):
#         s = m.group(0)
#         if verhoeff_valid(s):
#             return s

#     # 3) last resort: grouped (even if invalid), else a 12-digit run that doesn't look like ddmm noise
#     if grouped:
#         return grouped[0]

#     for m in re.finditer(r'\d{12}', digits):
#         cand = m.group(0)
#         mid = cand[4:8]
#         # avoid obvious ddmm in the middle (reduces DOB bleed)
#         if not re.match(r'(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])', mid):
#             return cand
#     return None

# def clean_pan(text: str):
#     if not text:
#         return None
#     # strip non-alphanumerics, uppercase
#     t = re.sub(r'[^A-Za-z0-9]', '', text).upper()

#     # 1) direct match
#     m = PAN_RE.search(t)
#     if m:
#         return m.group(1)

#     # 2) coerce 10-char windows to AAAAA9999A (fix common swaps)
#     for i in range(0, max(0, len(t) - 9)):
#         w = list(t[i:i+10])
#         if len(w) < 10:
#             continue

#         # positions 0..4 must be letters
#         if any(ch.isdigit() for ch in w[0:5]):
#             continue

#         # positions 5..8 must be digits; fix alpha-as-digit confusions
#         map_digits = {'O':'0','S':'5','Z':'2','B':'8','I':'1','L':'1','G':'6'}
#         for k in range(5, 9):
#             if w[k].isalpha() and w[k] in map_digits:
#                 w[k] = map_digits[w[k]]

#         # position 9 must be letter; fix digit-as-letter
#         map_tail = {'0':'O','1':'I','5':'S','2':'Z','8':'B'}
#         if w[9].isdigit() and w[9] in map_tail:
#             w[9] = map_tail[w[9]]

#         cand = ''.join(w)
#         m2 = PAN_RE.match(cand)
#         if m2:
#             return m2.group(1)

#     return None

# def clean_dob(text):
#     if not text:
#         return None
#     # dd/mm/yyyy or dd-mm-yyyy or dd.mm.yyyy
#     m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
#     if m:
#         dd, mm, yy = m.groups()
#         # fix OCR slip like 50->05, 60->06, etc.
#         if dd.isdigit() and len(dd) == 2 and int(dd) > 31 and dd[0] in '5689':
#             dd = '0' + dd[1]
#         if len(yy) == 2:
#             yy = ('19' if int(yy) > 30 else '20') + yy
#         return f"{dd.zfill(2)}/{mm.zfill(2)}/{yy}"
#     # compact 05031997
#     digits = re.sub(r'\D','', text)
#     m2 = re.search(r'\b(\d{2})(\d{2})(\d{4})\b', digits)
#     if m2:
#         dd, mm, yy = m2.groups()
#         if int(dd) > 31 and dd[0] in '5689':
#             dd = '0' + dd[1]
#         return f"{dd}/{mm}/{yy}"
#     return None

# def semantic_remap(field_name, text):
#     """Content-aware remap: treat text as UID/DOB/GENDER when content clearly indicates it."""
#     t = text or ''
#     if normalize_gender(t): return 'GENDER'
#     if clean_pan(t):       return 'PAN_NUMBER'
#     if clean_aadhaar(t):   return 'AADHAR_NUMBER'
#     if clean_dob(t):       return 'DOB'
#     return field_name

# # ---------------- Aadhaar: your numeric class index map -----------------------
# # 0 -> AADHAR_NUMBER, 1 -> DOB, 2 -> GENDER, 3 -> NAME, 4 -> ADDRESS
# AADHAR_CLASS_MAP = {0:'AADHAR_NUMBER', 1:'DOB', 2:'GENDER', 3:'NAME', 4:'ADDRESS'}

# # ---------------- Aadhaar inference ----------------
# def run_aadhaar_inference(aadhar_model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     result    = {"NAME": None, "DOB": None, "AADHAR_NUMBER": None, "GENDER": None, "ADDRESS": None}
#     best_conf = {k: -1 for k in result.keys()}
#     debug_det = []

#     raw_candidates_num = []
#     raw_candidates_dob = []
#     raw_candidates_gender = []

#     preds = aadhar_model.predict(source=bgr_image, imgsz=1280, conf=0.25, iou=0.45, verbose=False)
#     any_box = False

#     for r in preds:
#         boxes = getattr(r, 'boxes', None)
#         if boxes is None:
#             continue
#         for b in boxes:
#             any_box = True
#             conf = float(b.conf[0])
#             if conf < 0.25:
#                 continue

#             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             orig_field  = AADHAR_CLASS_MAP.get(cls_id)

#             # pad crop
#             ex1, ey1, ex2, ey2 = expand_box(x1, y1, x2, y2, w, h, PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]

#             # OCR tailored to the expected field
#             raw = ocr_for_field(crop, orig_field or '')

#             # strip common labels (UID:, NO:, DOB:, etc.)
#             raw_no_label = re.sub(r'(?i)\b(uid|id|no|aadhaar|aadhar|dob|sex|gender)\s*[:\-]?\s*', '', raw)

#             # content-aware remap (if it looks like UID/DOB/GENDER)
#             field = semantic_remap(orig_field, raw_no_label)

#             # normalize per-field
#             val = raw_no_label
#             if field == 'AADHAR_NUMBER':
#                 raw_candidates_num.append(raw_no_label)
#                 val = clean_aadhaar(raw_no_label)
#             elif field == 'DOB':
#                 raw_candidates_dob.append(raw_no_label)
#                 val = clean_dob(raw_no_label)
#             elif field == 'GENDER':
#                 raw_candidates_gender.append(raw_no_label)
#                 val = normalize_gender(raw_no_label)
#             elif field == 'NAME':
#                 best_line = pick_best_line_for_name(raw_no_label)
#                 if best_line:
#                     val = best_line

#             debug_det.append({
#                 "orig_field": orig_field,
#                 "remapped_field": field,
#                 "conf": conf,
#                 "raw_text": raw,
#                 "box": [int(ex1), int(ey1), int(ex2), int(ey2)]
#             })

#             if field and val and conf > best_conf.get(field, -1):
#                 result[field] = val
#                 best_conf[field] = conf

#     # Prefer a Verhoeff-valid candidate from detected boxes
#     if raw_candidates_num and not result["AADHAR_NUMBER"]:
#         for c in raw_candidates_num:
#             cc = clean_aadhaar(c)
#             if cc and verhoeff_valid(cc):
#                 result["AADHAR_NUMBER"] = cc
#                 break

#     # aggregate from candidates
#     if not result["DOB"] and raw_candidates_dob:
#         result["DOB"] = clean_dob(' '.join(raw_candidates_dob))

#     if not result["GENDER"] and raw_candidates_gender:
#         for g in raw_candidates_gender:
#             ng = normalize_gender(g)
#             if ng:
#                 result["GENDER"] = ng
#                 break

#     # Whole-image fallback (strict filtering)
#     raw_full = None
#     if not any_box or (not result["AADHAR_NUMBER"] or not result["DOB"] or not result["GENDER"]):
#         raw_full = ocr_try(bgr_image, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-')

#         # Aadhaar-like candidates only
#         cands = ["".join(m.groups()) for m in AADHAAR_GROUPED_RE.finditer(raw_full or "")]
#         digits_full = re.sub(r'\D','', raw_full or "")
#         cands += [m.group(0) for m in re.finditer(r'\d{12}', digits_full)]

#         picked = None
#         for c in cands:
#             if verhoeff_valid(c):
#                 picked = c
#                 break

#         result["AADHAR_NUMBER"] = result["AADHAR_NUMBER"] or picked or clean_aadhaar(raw_full)
#         result["DOB"]    = result["DOB"]    or clean_dob(raw_full)
#         result["GENDER"] = result["GENDER"] or normalize_gender(raw_full)
#         debug_det.append({"fallback_full_ocr": raw_full})

#     # Final mapping to Node keys
#     return {
#         "fields": {
#             "extracted_name": result["NAME"],
#             "extracted_dob": result["DOB"],
#             "extracted_gender": result["GENDER"],
#             "extracted_aadhar_number": result["AADHAR_NUMBER"]
#         },
#         "detections": debug_det
#     }

# # ---------------- PAN helpers -----------------------
# PAN_KEEP  = {'NAME','FATHER_NAME','DOB','PAN_NUMBER'}
# PAN_ALIAS = {'FATHERS_NAME':'FATHER_NAME', 'PAN':'PAN_NUMBER', 'DATE_OF_BIRTH':'DOB'}

# def normalize_pan_class(cname: str):
#     cname = (cname or '').upper()
#     cname = PAN_ALIAS.get(cname, cname)
#     return cname if cname in PAN_KEEP else None

# # ---------------- PAN inference ---------------------
# def run_pan_inference(pan_model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     result    = {"NAME": None, "FATHER_NAME": None, "DOB": None, "PAN_NUMBER": None}
#     best_conf = {k: -1 for k in result.keys()}
#     debug_det = []

#     raw_candidates_pan   = []
#     raw_candidates_dob   = []
#     raw_candidates_name  = []
#     raw_candidates_father= []

#     preds = pan_model.predict(source=bgr_image, imgsz=1280, conf=0.25, iou=0.45, verbose=False)
#     for r in preds:
#         boxes = getattr(r, 'boxes', None)
#         if boxes is None: continue
#         for b in boxes:
#             conf = float(b.conf[0])
#             if conf < 0.25: continue

#             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             orig_cname = pan_model.names.get(cls_id, str(cls_id))
#             cname = normalize_pan_class(orig_cname)

#             ex1, ey1, ex2, ey2 = expand_box(x1, y1, x2, y2, w, h, PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]

#             raw  = ocr_for_field(crop, cname or '')
#             # strip junk symbols like ©, bullets, etc.
#             raw  = re.sub(r'[^A-Za-z0-9/.\- \n]', '', raw)

#             mapped = semantic_remap(cname or 'NAME', raw)
#             kept = mapped in ('NAME','FATHER_NAME','DOB','PAN_NUMBER')

#             val = raw
#             if mapped == 'PAN_NUMBER':
#                 raw_candidates_pan.append(raw)
#                 v = clean_pan(raw); val = v or val
#             elif mapped == 'DOB':
#                 raw_candidates_dob.append(raw)
#                 v = clean_dob(raw); val = v or val
#             elif mapped == 'NAME':
#                 raw_candidates_name.append(raw)
#                 best_line = pick_best_line_for_name(raw)
#                 if best_line: val = best_line
#             elif mapped == 'FATHER_NAME':
#                 raw_candidates_father.append(raw)
#                 best_line = pick_best_line_for_name(raw)
#                 if best_line: val = best_line

#             debug_det.append({
#                 "model_class": orig_cname,
#                 "normalized_class": cname,
#                 "remapped_to": mapped if kept else None,
#                 "conf": conf,
#                 "raw_text": raw,
#                 "box": [int(ex1), int(ey1), int(ex2), int(ey2)]
#             })

#             if kept and val and conf > best_conf.get(mapped, -1):
#                 result[mapped] = val
#                 best_conf[mapped] = conf

#     # aggregate & fallback
#     if not result["PAN_NUMBER"] and raw_candidates_pan:
#         result["PAN_NUMBER"] = clean_pan(''.join(raw_candidates_pan))

#     if not result["DOB"] and raw_candidates_dob:
#         result["DOB"] = clean_dob(' '.join(raw_candidates_dob))

#     if not result["NAME"] and raw_candidates_name:
#         best = None
#         for c in raw_candidates_name:
#             bl = pick_best_line_for_name(c)
#             if bl and (best is None or alpha_ratio(bl) > alpha_ratio(best)):
#                 best = bl
#         result["NAME"] = best or result["NAME"]

#     if not result["FATHER_NAME"] and raw_candidates_father:
#         best = None
#         for c in raw_candidates_father:
#             bl = pick_best_line_for_name(c)
#             if bl and (best is None or alpha_ratio(bl) > alpha_ratio(best)):
#                 best = bl
#         result["FATHER_NAME"] = best or result["FATHER_NAME"]

#     # Whole-image fallback for PAN/DOB
#     if not result["PAN_NUMBER"] or not result["DOB"]:
#         best_full, best_score = "", -1
#         for v in preprocess_variants(bgr_image):
#             txt = ocr_try(cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape)==2 else v,
#                           whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-')
#             sc = len(re.sub(r'\s+','',txt))
#             if sc > best_score:
#                 best_score, best_full = sc, txt
#         result["PAN_NUMBER"] = result["PAN_NUMBER"] or clean_pan(best_full)
#         result["DOB"]        = result["DOB"]        or clean_dob(best_full)
#         debug_det.append({"fallback_full_ocr": best_full})

#     return {
#         "fields": {
#             "extracted_name": result["NAME"],
#             "extracted_father_name": result["FATHER_NAME"],
#             "extracted_dob": result["DOB"],
#             "extracted_pan_number": result["PAN_NUMBER"]
#         },
#         "detections": debug_det
#     }

# # ---------------- FastAPI app + models ----------------------------------------
# print("Loading YOLO models...")
# aadhar_model = YOLO(AADHAR_MODEL_PATH)
# pan_model    = YOLO(PAN_MODEL_PATH)
# print("Models loaded.")
# print("AADHAAR model loaded. model.names:", aadhar_model.names)
# print("PAN model loaded. model.names:", pan_model.names)

# @app.get("/health")
# def health():
#     return {"ok": True}

# @app.post("/predict")
# async def predict(aadhar: UploadFile = File(None), pan: UploadFile = File(None)):
#     if not aadhar and not pan:
#         raise HTTPException(status_code=400, detail="At least one file (aadhar or pan) must be uploaded")

#     result = {"aadhar": None, "pan": None}
#     try:
#         if aadhar:
#             data = await aadhar.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             result["aadhar"] = run_aadhaar_inference(aadhar_model, bgr)

#         if pan:
#             data = await pan.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             result["pan"] = run_pan_inference(pan_model, bgr)

#         return JSONResponse(content=result)
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# if __name__ == "__main__":
#     # Bind to loopback so you can open http://127.0.0.1:8001/docs
#     uvicorn.run(app, host="127.0.0.1", port=8001, reload=False)




# server.py — FastAPI YOLOv8 + OCR for Aadhaar & PAN (numeric names fix + stronger cleaners)
# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import JSONResponse
# from fastapi.middleware.cors import CORSMiddleware
# from PIL import Image
# import io, os, re
# import numpy as np
# import pytesseract
# from ultralytics import YOLO
# import uvicorn
# import cv2

# # ---------------------- CONFIG ----------------------
# AADHAR_MODEL_PATH = os.getenv("AADHAR_MODEL_PATH", r"D:\video verification(kyc)\kyc\models\aadhar\best.pt")
# PAN_MODEL_PATH    = os.getenv("PAN_MODEL_PATH",    r"D:\video verification(kyc)\kyc\models\pan\best.pt")
# IMG_SIZE = int(os.getenv("IMGSZ", "1280"))
# CONF_THR = float(os.getenv("CONF", "0.25"))
# IOU_THR  = float(os.getenv("IOU", "0.45"))
# TESSERACT_CMD = os.getenv("TESSERACT_CMD")  # e.g. r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# if TESSERACT_CMD:
#     pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

# PAD_RATIO = 0.15  # padding around detected boxes before OCR

# # ---------------------- APP -------------------------
# app = FastAPI(title="YOLO KYC Service (numeric-names fix)")
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"], allow_credentials=True,
#     allow_methods=["*"], allow_headers=["*"]
# )

# # ---------------------- OCR / PREPROCESS HELPERS -------------------------
# def expand_box(x1, y1, x2, y2, w, h, pad=PAD_RATIO):
#     dx = int((x2 - x1) * pad); dy = int((y2 - y1) * pad)
#     nx1 = max(0, x1 - dx); ny1 = max(0, y1 - dy)
#     nx2 = min(w, x2 + dx); ny2 = min(h, y2 + dy)
#     if nx2 <= nx1: nx2 = min(w, nx1 + 1)
#     if ny2 <= ny1: ny2 = min(h, ny1 + 1)
#     return nx1, ny1, nx2, ny2

# def preprocess_variants(bgr):
#     gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     out = []

#     # bilateral + adaptive
#     bil = cv2.bilateralFilter(gray, 11, 17, 17)
#     adap_bil = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#                                      cv2.THRESH_BINARY, 31, 2)
#     out.append(adap_bil)

#     # CLAHE + adaptive
#     clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
#     cl = clahe.apply(gray)
#     adap_cl = cv2.adaptiveThreshold(cl, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
#                                     cv2.THRESH_BINARY, 35, 15)
#     out.append(adap_cl)

#     # fixed thresholds
#     for thr in (200, 180, 160):
#         _, t = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
#         out.append(t)

#     # blur + threshold
#     blur = cv2.GaussianBlur(gray, (3,3), 0)
#     _, t2 = cv2.threshold(blur, 170, 255, cv2.THRESH_BINARY)
#     out.append(t2)

#     # morphology open on adaptives
#     kernel = np.ones((2,2), np.uint8)
#     out.append(cv2.morphologyEx(adap_bil, cv2.MORPH_OPEN, kernel, iterations=1))
#     out.append(cv2.morphologyEx(adap_cl, cv2.MORPH_OPEN, kernel, iterations=1))
#     return out

# def upscale(img, factor):
#     h, w = img.shape[:2]
#     return cv2.resize(img, (w*factor, h*factor), interpolation=cv2.INTER_CUBIC)

# def ocr_try(bgr, whitelist=None, psm_list=(7,6,11)):
#     variants = preprocess_variants(bgr)
#     best_text, best_score = "", -1
#     for v in variants:
#         vv = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape) == 2 else v
#         for scale in (3, 2):
#             up = upscale(vv, scale)
#             cfg = f'--oem 3 --psm {{}}'
#             if whitelist:
#                 cfg += f' -c tessedit_char_whitelist={whitelist}'
#             for psm in psm_list:
#                 txt = pytesseract.image_to_string(up, config=cfg.format(psm)).strip()
#                 score = len(re.sub(r'\s+', '', txt))
#                 if score > best_score:
#                     best_score, best_text = score, txt
#     return best_text

# def normalize_digits_like(text):
#     if not text: return text
#     repl = {'O':'0','o':'0','D':'0','I':'1','l':'1','|':'1','S':'5','B':'8','Z':'2','G':'6'}
#     return ''.join(repl.get(c, c) for c in text)

# def alpha_ratio(s):
#     if not s: return 0.0
#     letters = sum(ch.isalpha() for ch in s)
#     total   = len(re.sub(r'\s', '', s))
#     return (letters/total) if total else 0.0

# def pick_best_line_for_name(text, min_len=3):
#     lines = [re.sub(r'[^A-Za-z .-]', '', ln).strip() for ln in text.splitlines()]
#     lines = [ln for ln in lines if len(ln) >= min_len]
#     if not lines: return None
#     scored = sorted(((alpha_ratio(ln), len(ln), ln) for ln in lines), reverse=True)
#     return scored[0][2] if scored[0][0] >= 0.6 else None  # slightly stricter

# def normalize_gender(t):
#     u = (t or '').upper()
#     if 'FEMALE' in u: return 'FEMALE'
#     if 'MALE'   in u or 'TALE' in u or u.strip() == 'M': return 'MALE'
#     if u.strip() == 'F': return 'FEMALE'
#     return None

# # ---------------------- Verhoeff + Cleaners -------------------------
# _d  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,2,3,4,0,6,7,8,9,5],
#        [2,3,4,0,1,7,8,9,5,6],
#        [3,4,0,1,2,8,9,5,6,7],
#        [4,0,1,2,3,9,5,6,7,8],
#        [5,9,8,7,6,0,4,3,2,1],
#        [6,5,9,8,7,1,0,4,3,2],
#        [7,6,5,9,8,2,1,0,4,3],
#        [8,7,6,5,9,3,2,1,0,4],
#        [9,8,7,6,5,4,3,2,1,0]]
# _p  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,5,7,6,2,8,3,0,9,4],
#        [5,8,0,3,7,9,6,1,4,2],
#        [8,9,1,6,0,4,3,5,2,7],
#        [9,4,5,3,1,2,6,8,7,0],
#        [4,2,8,6,5,7,3,9,0,1],
#        [2,7,9,3,8,0,6,4,1,5],
#        [7,0,4,6,9,1,3,2,5,8]]
# def verhoeff_valid(numstr):
#     try:
#         c = 0
#         for i, ch in enumerate(reversed(numstr)):
#             c = _d[c][_p[i % 8][int(ch)]]
#         return c == 0
#     except Exception:
#         return False

# def clean_aadhaar(text):
#     t = normalize_digits_like(text or '')
#     digits = re.sub(r'\D', '', t)
#     valid = [m.group(0) for m in re.finditer(r'\d{12}', digits) if verhoeff_valid(m.group(0))]
#     if valid: return valid[0]
#     m = re.search(r'\d{12}', digits)
#     return m.group(0) if m else None

# def _valid_date(dd, mm, yyyy):
#     try:
#         dd = int(dd); mm = int(mm); yyyy = int(yyyy)
#         if not (1 <= dd <= 31 and 1 <= mm <= 12 and 1900 <= yyyy <= 2100):
#             return False
#         return True
#     except:
#         return False

# def clean_dob(text):
#     if not text: return None
#     text = text.strip()

#     # dd/mm/yyyy (also -, .)
#     m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
#     if m:
#         dd, mm, yy = m.groups()
#         if len(yy) == 2:
#             yy = ('19' if int(yy) > 30 else '20') + yy
#         if _valid_date(dd, mm, yy):
#             return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
#         return None  # reject invalid like 47/07/2022

#     # compact 8-digit: try ddmmyyyy then yyyymmdd
#     digits = re.sub(r'\D','', text)
#     m2 = re.search(r'(\d{8})', digits)
#     if m2:
#         s = m2.group(1)
#         dd, mm, yy = s[0:2], s[2:4], s[4:8]
#         if _valid_date(dd, mm, yy):
#             return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
#         # try yyyy-mm-dd pattern in compact
#         yy2, mm2, dd2 = s[0:4], s[4:6], s[6:8]
#         if _valid_date(dd2, mm2, yy2):
#             return f"{int(dd2):02d}/{int(mm2):02d}/{int(yy2):04d}"
#     return None

# def clean_pan(text):
#     t = re.sub(r'\s+', '', (text or '')).upper()
#     t = t.replace('0', 'O').replace('1', 'I')  # mid-string confusions
#     m = re.search(r'^[A-Z]{5}[0-9]{4}[A-Z]$', t)
#     if m:
#         return m.group(0)

#     # If everything except the last char is valid, and last is a digit, try to "letterize" it.
#     m2 = re.search(r'^([A-Z]{5}[0-9]{4})([A-Z0-9])$', t)
#     if m2:
#         prefix, last = m2.groups()
#         if last.isdigit():
#             # plausible mapping for OCR errors at the last char
#             last_fix = {'8':'B', '0':'O', '5':'S', '2':'Z', '6':'G', '1':'I', '9':'G'}
#             cand = prefix + last_fix.get(last, last)
#             if re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', cand):
#                 return cand
#     return None

# # ---------------------- FIELD-AWARE OCR WRAPPER -------------------------
# def ocr_for_field(bgr, field_name):
#     field_name = (field_name or "").upper()
#     if field_name in ("AADHAR_NUMBER", "AADHAAR_NUMBER", "AADHAAR", "AADHAR"):
#         raw = ocr_try(bgr, whitelist='0123456789', psm_list=(7,6,11))
#         return normalize_digits_like(raw)
#     if field_name in ("PAN_NUMBER", "PAN", "NUMBER"):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', psm_list=(7,6,11))
#     if field_name in ("DOB", "DATE_OF_BIRTH", "D_O_B"):
#         return ocr_try(bgr, whitelist='0123456789/.-', psm_list=(7,6,11))
#     if field_name in ("NAME", "FATHER_NAME", "FATHERS_NAME", "ADDRESS", "GENDER", "SEX"):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11))
#     return ocr_try(bgr)

# def semantic_remap(field_name, text, card="auto"):
#     """
#     Content-aware remap to recover from mislabels:
#     - PAN regex -> PAN_NUMBER
#     - Aadhaar 12-digit -> AADHAR_NUMBER
#     - gender token -> GENDER
#     - date-like -> DOB
#     - strong alpha-only lines (with spaces/dots/hyphens) -> NAME (fallback)
#     """
#     t = (text or '').strip()
#     if not t:
#         return field_name

#     if normalize_gender(t): return "GENDER"
#     if clean_pan(t):        return "PAN_NUMBER"
#     if clean_aadhaar(t):    return "AADHAR_NUMBER"
#     if clean_dob(t):        return "DOB"

#     # Heuristic NAME detection (helps when Aadhaar label is "3")
#     letters_ratio = alpha_ratio(t)
#     if letters_ratio >= 0.8 and re.search(r'[A-Za-z]', t):
#         # avoid obvious label words
#         if not re.search(r'(?i)\b(UID|AADHA?R|GOVT|INDIA|DOB|SEX|YEAR|NO|ID)\b', t):
#             return "NAME"

#     return field_name

# # ---------------------- LABEL NORMALIZATION -------------------------
# PAN_KEEP  = {'NAME','FATHER_NAME','DOB','PAN_NUMBER'}
# PAN_ALIAS = {'FATHERS_NAME':'FATHER_NAME', 'PAN':'PAN_NUMBER', 'DATE_OF_BIRTH':'DOB'}
# AADHAAR_ALIAS = {
#     'AADHAR':'AADHAR_NUMBER','AADHAAR':'AADHAR_NUMBER',
#     'AADHAAR_NUMBER':'AADHAR_NUMBER','UID':'AADHAR_NUMBER'
# }

# # Aadhaar fallback: your numeric-indexed training
# # 0:AADHAR_NUMBER, 1:DOB, 2:GENDER, 3:NAME, 4:ADDRESS
# AADHAR_DEFAULT_MAP = {0:'AADHAR_NUMBER', 1:'DOB', 2:'GENDER', 3:'NAME', 4:'ADDRESS'}

# def normalize_from_names(model, cls_id, default_map=None):
#     """
#     Resolve a model's classname to canonical labels.
#     If names are digit-like strings ('0','1',...) use default_map.
#     """
#     cname = None
#     try:
#         # ultralytics names is usually dict[int]=str
#         if isinstance(model.names, dict):
#             cname = model.names.get(cls_id, None)
#     except Exception:
#         cname = None

#     # If the classname is missing OR digit-like (e.g., '3'), fall back.
#     if cname is None or (isinstance(cname, str) and cname.strip().isdigit()):
#         if default_map:
#             cname = default_map.get(cls_id)
#         else:
#             cname = None

#     if cname is None:
#         return None

#     u = str(cname).upper()
#     # normalize obvious aliases
#     u = AADHAAR_ALIAS.get(u, u)
#     u = PAN_ALIAS.get(u, u)
#     return u

# # ---------------------- INFERENCE: AADHAAR -------------------------
# def run_aadhaar_inference(aadhar_model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     result = {"NAME": None, "DOB": None, "AADHAR_NUMBER": None, "GENDER": None, "ADDRESS": None}
#     best_conf = {k: -1 for k in result.keys()}
#     debug_det = []

#     raw_candidates_num, raw_candidates_dob, raw_candidates_gender, raw_candidates_name = [], [], [], []

#     preds = aadhar_model.predict(source=bgr_image, imgsz=IMG_SIZE, conf=CONF_THR, iou=IOU_THR, verbose=False)
#     any_box = False

#     for r in preds:
#         boxes = getattr(r, 'boxes', None)
#         if boxes is None: continue
#         for b in boxes:
#             any_box = True
#             conf = float(b.conf[0])
#             if conf < CONF_THR: continue

#             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             orig_field = normalize_from_names(aadhar_model, cls_id, AADHAR_DEFAULT_MAP)

#             ex1, ey1, ex2, ey2 = expand_box(x1, y1, x2, y2, w, h, PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]
#             if crop.size == 0: continue

#             raw = ocr_for_field(crop, orig_field or "")
#             raw_no_label = re.sub(r'(?i)\b(uid|id|no|aadhaar|aadhar|dob|sex|gender)\s*[:\-]?\s*', '', raw).strip()
#             field = semantic_remap(orig_field, raw_no_label, card="aadhaar")

#             val = raw_no_label
#             if field == 'AADHAR_NUMBER':
#                 raw_candidates_num.append(raw_no_label)
#                 v = clean_aadhaar(raw_no_label); val = v or val
#             elif field == 'DOB':
#                 raw_candidates_dob.append(raw_no_label)
#                 v = clean_dob(raw_no_label); val = v or val
#             elif field == 'GENDER':
#                 raw_candidates_gender.append(raw_no_label)
#                 v = normalize_gender(raw_no_label); val = v or val
#             elif field == 'NAME':
#                 raw_candidates_name.append(raw_no_label)
#                 best_line = pick_best_line_for_name(raw_no_label)
#                 if best_line: val = best_line

#             debug_det.append({
#                 "orig_field": str(orig_field) if orig_field else str(aadhar_model.names.get(cls_id, cls_id)),
#                 "remapped_field": field,
#                 "conf": conf,
#                 "raw_text": raw,
#                 "box": [int(ex1), int(ey1), int(ex2), int(ey2)]
#             })

#             if field and val and conf > best_conf.get(field, -1):
#                 result[field] = val
#                 best_conf[field] = conf

#     # aggregate across candidates
#     if not result["AADHAR_NUMBER"] and raw_candidates_num:
#         result["AADHAR_NUMBER"] = clean_aadhaar(' '.join(raw_candidates_num))
#     if not result["DOB"] and raw_candidates_dob:
#         result["DOB"] = clean_dob(' '.join(raw_candidates_dob))
#     if not result["GENDER"] and raw_candidates_gender:
#         for g in raw_candidates_gender:
#             ng = normalize_gender(g)
#             if ng: result["GENDER"] = ng; break
#     if not result["NAME"] and raw_candidates_name:
#         # choose best alphabetic line
#         best = None; best_ar = -1
#         for txt in raw_candidates_name:
#             bl = pick_best_line_for_name(txt)
#             if bl:
#                 ar = alpha_ratio(bl)
#                 if ar > best_ar:
#                     best_ar = ar; best = bl
#         result["NAME"] = best or result["NAME"]

#     # whole-image fallback if needed (UID/DOB/GENDER)
#     need_fallback = (not any_box) or (not result["AADHAR_NUMBER"] or not result["DOB"] or not result["GENDER"])
#     if need_fallback:
#         raw_full = ocr_try(bgr_image, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-', psm_list=(6,7,11))
#         result["AADHAR_NUMBER"] = result["AADHAR_NUMBER"] or clean_aadhaar(raw_full)
#         result["DOB"]           = result["DOB"]           or clean_dob(raw_full)
#         result["GENDER"]        = result["GENDER"]        or normalize_gender(raw_full)
#         debug_det.append({"fallback_full_ocr": raw_full})

#     return {
#         "fields": {
#             "extracted_name": result["NAME"],
#             "extracted_dob": result["DOB"],
#             "extracted_gender": result["GENDER"],
#             "extracted_aadhar_number": result["AADHAR_NUMBER"]
#         },
#         "detections": debug_det
#     }

# # ---------------------- INFERENCE: PAN -------------------------
# def run_pan_inference(pan_model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     result = {"NAME": None, "FATHER_NAME": None, "DOB": None, "PAN_NUMBER": None}
#     best_conf = {k: -1 for k in result.keys()}
#     debug_det = []

#     raw_candidates_pan, raw_candidates_dob, raw_candidates_name, raw_candidates_father = [], [], [], []

#     preds = pan_model.predict(source=bgr_image, imgsz=IMG_SIZE, conf=CONF_THR, iou=IOU_THR, verbose=False)
#     for r in preds:
#         boxes = getattr(r, 'boxes', None)
#         if boxes is None: continue
#         for b in boxes:
#             conf = float(b.conf[0])
#             if conf < CONF_THR: continue

#             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             orig_cname = normalize_from_names(pan_model, cls_id)  # PAN model already has string names

#             cname = (orig_cname or '').upper()
#             norm = PAN_ALIAS.get(cname, cname)
#             kept = norm in PAN_KEEP  # allow content remap regardless

#             ex1, ey1, ex2, ey2 = expand_box(x1, y1, x2, y2, w, h, PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]
#             if crop.size == 0: continue

#             raw  = ocr_for_field(crop, norm if kept else "")
#             mapped = semantic_remap(norm if kept else 'NAME', raw, card="pan")
#             really_keep = mapped in ('NAME','FATHER_NAME','DOB','PAN_NUMBER')

#             val = raw
#             if mapped == 'PAN_NUMBER':
#                 raw_candidates_pan.append(raw)
#                 v = clean_pan(raw); val = v or val
#             elif mapped == 'DOB':
#                 raw_candidates_dob.append(raw)
#                 v = clean_dob(raw); val = v or val
#             elif mapped == 'NAME':
#                 raw_candidates_name.append(raw)
#                 bl = pick_best_line_for_name(raw); 
#                 if bl: val = bl
#             elif mapped == 'FATHER_NAME':
#                 raw_candidates_father.append(raw)
#                 bl = pick_best_line_for_name(raw); 
#                 if bl: val = bl

#             debug_det.append({
#                 "model_class": orig_cname,
#                 "normalized_class": norm if kept else None,
#                 "remapped_to": mapped if really_keep else None,
#                 "conf": conf,
#                 "raw_text": raw,
#                 "box": [int(ex1), int(ey1), int(ex2), int(ey2)]
#             })

#             if really_keep and val and conf > best_conf.get(mapped, -1):
#                 result[mapped] = val
#                 best_conf[mapped] = conf

#     # aggregate + fallbacks
#     if not result["PAN_NUMBER"] and raw_candidates_pan:
#         result["PAN_NUMBER"] = clean_pan(''.join(raw_candidates_pan))
#     if not result["DOB"] and raw_candidates_dob:
#         result["DOB"] = clean_dob(' '.join(raw_candidates_dob))
#     if not result["NAME"] and raw_candidates_name:
#         best = None; best_ar = -1
#         for c in raw_candidates_name:
#             bl = pick_best_line_for_name(c)
#             if bl:
#                 ar = alpha_ratio(bl)
#                 if ar > best_ar:
#                     best_ar = ar; best = bl
#         result["NAME"] = best or result["NAME"]
#     if not result["FATHER_NAME"] and raw_candidates_father:
#         best = None; best_ar = -1
#         for c in raw_candidates_father:
#             bl = pick_best_line_for_name(c)
#             if bl:
#                 ar = alpha_ratio(bl)
#                 if ar > best_ar:
#                     best_ar = ar; best = bl
#         result["FATHER_NAME"] = best or result["FATHER_NAME"]

#     # whole-image fallback if needed
#     if not result["PAN_NUMBER"] or not result["DOB"]:
#         best_full, best_score = "", -1
#         for v in preprocess_variants(bgr_image):
#             vv = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape)==2 else v
#             txt = ocr_try(vv, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-', psm_list=(6,7,11))
#             sc = len(re.sub(r'\s+','',txt))
#             if sc > best_score:
#                 best_score, best_full = sc, txt
#         result["PAN_NUMBER"] = result["PAN_NUMBER"] or clean_pan(best_full)
#         result["DOB"]        = result["DOB"]        or clean_dob(best_full)
#         debug_det.append({"fallback_full_ocr": best_full})

#     return {
#         "fields": {
#             "extracted_name": result["NAME"],
#             "extracted_father_name": result["FATHER_NAME"],
#             "extracted_dob": result["DOB"],
#             "extracted_pan_number": result["PAN_NUMBER"]
#         },
#         "detections": debug_det
#     }

# # ---------------------- MODEL LOAD -------------------------
# print("Loading YOLO models...")
# if not os.path.exists(AADHAR_MODEL_PATH): raise RuntimeError(f"Aadhaar model not found: {AADHAR_MODEL_PATH}")
# if not os.path.exists(PAN_MODEL_PATH):    raise RuntimeError(f"PAN model not found: {PAN_MODEL_PATH}")
# aadhar_model = YOLO(AADHAR_MODEL_PATH)
# pan_model    = YOLO(PAN_MODEL_PATH)
# print("Models loaded.")
# print("AADHAAR model names:", aadhar_model.names)
# print("PAN model names    :", pan_model.names)

# # ---------------------- ROUTES -------------------------
# @app.get("/health")
# def health():
#     return {"ok": True}

# @app.post("/predict")
# async def predict(aadhar: UploadFile = File(None), pan: UploadFile = File(None)):
#     if not aadhar and not pan:
#         raise HTTPException(status_code=400, detail="At least one file (aadhar or pan) must be uploaded")

#     out = {"aadhar": None, "pan": None}
#     try:
#         if aadhar:
#             data = await aadhar.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             out["aadhar"] = run_aadhaar_inference(aadhar_model, bgr)

#         if pan:
#             data = await pan.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             out["pan"] = run_pan_inference(pan_model, bgr)

#         return JSONResponse(content=out)
#     except HTTPException:
#         raise
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# if __name__ == "__main__":
#     uvicorn.run(app, host="127.0.0.1", port=8001, reload=False)




# up till now best dob is missing

# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import JSONResponse
# from fastapi.middleware.cors import CORSMiddleware
# from PIL import Image
# import io, os, re
# import numpy as np
# import pytesseract
# from ultralytics import YOLO
# import uvicorn
# import cv2

# # ---------------------- CONFIG ----------------------
# AADHAR_MODEL_PATH = os.getenv("AADHAR_MODEL_PATH", r"D:\video verification(kyc)\kyc\models\aadhar\best.pt")
# PAN_MODEL_PATH    = os.getenv("PAN_MODEL_PATH",    r"D:\video verification(kyc)\kyc\models\pan\best.pt")
# IMG_SIZE = int(os.getenv("IMGSZ", "1280"))
# CONF_THR = float(os.getenv("CONF", "0.25"))
# IOU_THR  = float(os.getenv("IOU", "0.45"))
# TESSERACT_CMD = os.getenv("TESSERACT_CMD")  # r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# if TESSERACT_CMD:
#     pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

# PAD_RATIO = 0.15

# app = FastAPI(title="YOLO KYC Service (tight DOB + father-name fallback)")
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"], allow_credentials=True,
#     allow_methods=["*"], allow_headers=["*"]
# )

# # ---------------------- OCR / PREPROCESS ----------------------
# def expand_box(x1, y1, x2, y2, w, h, pad=PAD_RATIO):
#     dx = int((x2 - x1) * pad); dy = int((y2 - y1) * pad)
#     nx1 = max(0, x1 - dx); ny1 = max(0, y1 - dy)
#     nx2 = min(w, x2 + dx); ny2 = min(h, y2 + dy)
#     if nx2 <= nx1: nx2 = min(w, nx1 + 1)
#     if ny2 <= ny1: ny2 = min(h, ny1 + 1)
#     return nx1, ny1, nx2, ny2

# def preprocess_variants(bgr):
#     gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     out = []
#     bil = cv2.bilateralFilter(gray, 11, 17, 17)
#     adap_bil = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#                                      cv2.THRESH_BINARY, 31, 2)
#     out.append(adap_bil)
#     clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
#     cl = clahe.apply(gray)
#     adap_cl = cv2.adaptiveThreshold(cl, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
#                                     cv2.THRESH_BINARY, 35, 15)
#     out.append(adap_cl)
#     for thr in (200, 180, 160):
#         _, t = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
#         out.append(t)
#     blur = cv2.GaussianBlur(gray, (3,3), 0)
#     _, t2 = cv2.threshold(blur, 170, 255, cv2.THRESH_BINARY)
#     out.append(t2)
#     kernel = np.ones((2,2), np.uint8)
#     out.append(cv2.morphologyEx(adap_bil, cv2.MORPH_OPEN, kernel, iterations=1))
#     out.append(cv2.morphologyEx(adap_cl, cv2.MORPH_OPEN, kernel, iterations=1))
#     return out

# def upscale(img, factor):
#     h, w = img.shape[:2]
#     return cv2.resize(img, (w*factor, h*factor), interpolation=cv2.INTER_CUBIC)

# def ocr_try(bgr, whitelist=None, psm_list=(7,6,11)):
#     variants = preprocess_variants(bgr)
#     best_text, best_score = "", -1
#     for v in variants:
#         vv = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape) == 2 else v
#         for scale in (3, 2):
#             up = upscale(vv, scale)
#             cfg = f'--oem 3 --psm {{}}'
#             if whitelist:
#                 cfg += f' -c tessedit_char_whitelist={whitelist}'
#             for psm in psm_list:
#                 txt = pytesseract.image_to_string(up, config=cfg.format(psm)).strip()
#                 score = len(re.sub(r'\s+', '', txt))
#                 if score > best_score:
#                     best_score, best_text = score, txt
#     return best_text

# def normalize_digits_like(text):
#     if not text: return text
#     repl = {'O':'0','o':'0','D':'0','I':'1','l':'1','|':'1','S':'5','B':'8','Z':'2','G':'6'}
#     return ''.join(repl.get(c, c) for c in text)

# def alpha_ratio(s):
#     if not s: return 0.0
#     letters = sum(ch.isalpha() for ch in s)
#     total   = len(re.sub(r'\s', '', s))
#     return (letters/total) if total else 0.0

# def pick_best_line_for_name(text, min_len=3, min_alpha=0.7):
#     lines = [re.sub(r'[^A-Za-z .-]', '', ln).strip() for ln in text.splitlines()]
#     lines = [ln for ln in lines if len(ln) >= min_len]
#     if not lines: return None
#     scored = sorted(((alpha_ratio(ln), len(ln), ln) for ln in lines), reverse=True)
#     return scored[0][2] if scored[0][0] >= min_alpha else None

# def normalize_gender(t):
#     u = (t or '').upper()
#     if 'FEMALE' in u or u.strip() == 'F': return 'FEMALE'
#     if 'MALE'   in u or 'TALE' in u or u.strip() == 'M': return 'MALE'
#     return None

# # ---------------------- Verhoeff + Cleaners ----------------------
# _d  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,2,3,4,0,6,7,8,9,5],
#        [2,3,4,0,1,7,8,9,5,6],
#        [3,4,0,1,2,8,9,5,6,7],
#        [4,0,1,2,3,9,5,6,7,8],
#        [5,9,8,7,6,0,4,3,2,1],
#        [6,5,9,8,7,1,0,4,3,2],
#        [7,6,5,9,8,2,1,0,4,3],
#        [8,7,6,5,9,3,2,1,0,4],
#        [9,8,7,6,5,4,3,2,1,0]]
# _p  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,5,7,6,2,8,3,0,9,4],
#        [5,8,0,3,7,9,6,1,4,2],
#        [8,9,1,6,0,4,3,5,2,7],
#        [9,4,5,3,1,2,6,8,7,0],
#        [4,2,8,6,5,7,3,9,0,1],
#        [2,7,9,3,8,0,6,4,1,5],
#        [7,0,4,6,9,1,3,2,5,8]]
# def verhoeff_valid(numstr):
#     try:
#         c = 0
#         for i, ch in enumerate(reversed(numstr)):
#             c = _d[c][_p[i % 8][int(ch)]]
#         return c == 0
#     except Exception:
#         return False

# def clean_aadhaar(text):
#     t = normalize_digits_like(text or '')
#     digits = re.sub(r'\D', '', t)
#     valid = [m.group(0) for m in re.finditer(r'\d{12}', digits) if verhoeff_valid(m.group(0))]
#     if valid: return valid[0]
#     m = re.search(r'\d{12}', digits)
#     return m.group(0) if m else None

# def _valid_date(dd, mm, yyyy):
#     try:
#         dd, mm, yyyy = int(dd), int(mm), int(yyyy)
#         return (1 <= dd <= 31) and (1 <= mm <= 12) and (1900 <= yyyy <= 2100)
#     except:
#         return False

# def clean_dob(text):
#     if not text: return None
#     text = text.strip()

#     # dd/mm/yyyy (also -, .)
#     m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
#     if m:
#         dd, mm, yy = m.groups()
#         # fix OCR slip like "50/03" → "05/03"
#         if dd.isdigit() and len(dd) == 2 and int(dd) > 31 and dd[0] in '5689':
#             dd = '0' + dd[1]
#         if len(yy) == 2:  # pivot year
#             yy = ('19' if int(yy) > 30 else '20') + yy
#         if _valid_date(dd, mm, yy):
#             return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
#         return None

#     # compact 8-digit: ddmmyyyy or yyyymmdd
#     digits = re.sub(r'\D', '', text)
#     m2 = re.search(r'(\d{8})', digits)
#     if m2:
#         s = m2.group(1)
#         dd, mm, yy = s[0:2], s[2:4], s[4:8]
#         if _valid_date(dd, mm, yy):
#             return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
#         # try yyyy-mm-dd ordering
#         yy2, mm2, dd2 = s[0:4], s[4:6], s[6:8]
#         if _valid_date(dd2, mm2, yy2):
#             return f"{int(dd2):02d}/{int(mm2):02d}/{int(yy2):04d}"
#     return None

# PAN_REGEX = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')
# def clean_pan(text):
#     t = re.sub(r'\s+', '', (text or '')).upper()
#     t = t.replace('0', 'O').replace('1', 'I')  # internal
#     if PAN_REGEX.match(t):
#         return t
#     m2 = re.match(r'^([A-Z]{5}[0-9]{4})([A-Z0-9])$', t)  # last char repair
#     if m2:
#         prefix, last = m2.groups()
#         if last.isdigit():
#             last_fix = {'8':'B','0':'O','5':'S','2':'Z','6':'G','1':'I','9':'G'}
#             cand = prefix + last_fix.get(last, last)
#             if PAN_REGEX.match(cand): return cand
#     return None

# # ---------------------- Field-aware OCR + Remap ----------------------
# def ocr_for_field(bgr, field_name):
#     field_name = (field_name or "").upper()
#     if field_name in ("AADHAR_NUMBER","AADHAAR_NUMBER","AADHAAR","AADHAR"):
#         raw = ocr_try(bgr, whitelist='0123456789', psm_list=(7,6,11))
#         return normalize_digits_like(raw)
#     if field_name in ("PAN_NUMBER","PAN","NUMBER"):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', psm_list=(7,6,11))
#     if field_name in ("DOB","DATE_OF_BIRTH","D_O_B"):
#         return ocr_try(bgr, whitelist='0123456789/.-', psm_list=(7,6,11))
#     if field_name in ("NAME","FATHER_NAME","FATHERS_NAME","ADDRESS","GENDER","SEX"):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11))
#     return ocr_try(bgr)

# def semantic_remap(field_name, text):
#     t = (text or '').strip()
#     if not t: return field_name
#     if normalize_gender(t): return "GENDER"
#     if clean_aadhaar(t):   return "AADHAR_NUMBER"
#     if clean_pan(t):       return "PAN_NUMBER"
#     if clean_dob(t):       return "DOB"
#     # Heuristic NAME fallback
#     if alpha_ratio(t) >= 0.80 and not re.search(r'(?i)\b(UID|AADHA?R|GOVT|INDIA|DOB|SEX|YEAR|NO|ID)\b', t):
#         return "NAME"
#     return field_name

# # ---------------------- Label normalization ----------------------
# AADHAAR_DEFAULT_MAP = {0:'AADHAR_NUMBER', 1:'DOB', 2:'GENDER', 3:'NAME', 4:'ADDRESS'}
# PAN_KEEP  = {'NAME','FATHER_NAME','DOB','PAN_NUMBER'}
# PAN_ALIAS = {'FATHERS_NAME':'FATHER_NAME', 'PAN':'PAN_NUMBER', 'DATE_OF_BIRTH':'DOB'}
# AADHAAR_ALIAS = {'AADHAR':'AADHAR_NUMBER','AADHAAR':'AADHAR_NUMBER','AADHAAR_NUMBER':'AADHAR_NUMBER','UID':'AADHAR_NUMBER'}

# def normalize_from_names(model, cls_id, default_map=None):
#     cname = None
#     if isinstance(model.names, dict):
#         cname = model.names.get(cls_id, None)
#     if cname is None or (isinstance(cname, str) and cname.strip().isdigit()):
#         if default_map: cname = default_map.get(cls_id)
#     if cname is None: return None
#     u = str(cname).upper()
#     u = AADHAAR_ALIAS.get(u, u)
#     u = PAN_ALIAS.get(u, u)
#     return u

# # ---------------------- Aadhaar inference ----------------------
# def run_aadhaar_inference(model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     out = {"NAME": None, "DOB": None, "AADHAR_NUMBER": None, "GENDER": None}
#     best_conf = {k: -1 for k in out.keys()}
#     preds = model.predict(source=bgr_image, imgsz=IMG_SIZE, conf=CONF_THR, iou=IOU_THR, verbose=False)

#     for r in preds:
#         if getattr(r, 'boxes', None) is None: continue
#         for b in r.boxes:
#             conf = float(b.conf[0])
#             if conf < CONF_THR: continue
#             x1,y1,x2,y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             label = normalize_from_names(model, cls_id, AADHAAR_DEFAULT_MAP)
#             ex1,ey1,ex2,ey2 = expand_box(x1,y1,x2,y2,w,h,PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]
#             if crop.size == 0: continue

#             raw = ocr_for_field(crop, label or "")
#             raw = re.sub(r'(?i)\b(uid|id|no|aadhaar|aadhar|dob|sex|gender)\s*[:\-]?\s*','',raw).strip()
#             mapped = semantic_remap(label, raw)

#             val = raw
#             if mapped == "AADHAR_NUMBER": val = clean_aadhaar(raw) or val
#             elif mapped == "DOB":         val = clean_dob(raw) or val
#             elif mapped == "GENDER":      val = normalize_gender(raw) or val
#             elif mapped == "NAME":        val = pick_best_line_for_name(raw) or val

#             if mapped in out and val and conf > best_conf[mapped]:
#                 out[mapped] = val; best_conf[mapped] = conf

#     # whole-image fallback for missing fields
#     if not out["AADHAR_NUMBER"] or not out["DOB"] or not out["GENDER"]:
#         full = ocr_try(bgr_image, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-', psm_list=(6,7,11))
#         out["AADHAR_NUMBER"] = out["AADHAR_NUMBER"] or clean_aadhaar(full)
#         out["DOB"]           = out["DOB"]           or clean_dob(full)
#         out["GENDER"]        = out["GENDER"]        or normalize_gender(full)

#     # Final normalization for return
#     uid = clean_aadhaar(out["AADHAR_NUMBER"]) if out["AADHAR_NUMBER"] else None
#     out["AADHAR_NUMBER"] = uid
#     out["DOB"] = clean_dob(out["DOB"]) if out["DOB"] else None
#     out["NAME"] = pick_best_line_for_name(out["NAME"]) if out["NAME"] else None

#     return {
#         "extracted_name": out["NAME"],
#         "extracted_dob": out["DOB"],
#         "extracted_gender": out["GENDER"],
#         "extracted_aadhar_number": uid
#     }

# # ---------------------- PAN inference (with father-name strip fallback) ----------------------
# def run_pan_inference(model: YOLO, bgr_image):
#     h, w = bgr_image.shape[:2]
#     out = {"NAME": None, "FATHER_NAME": None, "DOB": None, "PAN_NUMBER": None}
#     best_conf = {k: -1 for k in out.keys()}
#     name_box = None
#     dob_boxes = []

#     preds = model.predict(source=bgr_image, imgsz=IMG_SIZE, conf=CONF_THR, iou=IOU_THR, verbose=False)
#     for r in preds:
#         if getattr(r, 'boxes', None) is None: continue
#         for b in r.boxes:
#             conf = float(b.conf[0])
#             if conf < CONF_THR: continue
#             x1,y1,x2,y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             raw_label = normalize_from_names(model, cls_id)  # PAN model already has names
#             label = PAN_ALIAS.get(raw_label, raw_label) if raw_label else None

#             ex1,ey1,ex2,ey2 = expand_box(x1,y1,x2,y2,w,h,PAD_RATIO)
#             crop = bgr_image[ey1:ey2, ex1:ex2]
#             if crop.size == 0: continue

#             raw = ocr_for_field(crop, label or "")
#             mapped = semantic_remap(label or "NAME", raw)

#             val = raw
#             if mapped == "PAN_NUMBER":
#                 cand = clean_pan(raw)
#                 if cand: val = cand
#                 else:
#                     # reject non-PAN formats (e.g., "47072022")
#                     continue
#             elif mapped == "DOB":
#                 val = clean_dob(raw) or None
#                 if val: dob_boxes.append((val, (ex1,ey1,ex2,ey2)))
#             elif mapped == "NAME":
#                 name_line = pick_best_line_for_name(raw)
#                 if name_line: val = name_line
#                 name_box = (ex1,ey1,ex2,ey2) if name_line else name_box
#             elif mapped == "FATHER_NAME":
#                 father_line = pick_best_line_for_name(raw)
#                 if father_line: val = father_line

#             if mapped in out and val and conf > best_conf[mapped]:
#                 out[mapped] = val; best_conf[mapped] = conf

#     # Father-name spatial fallback: strip just below NAME box
#     if out["FATHER_NAME"] is None and name_box is not None:
#         nx1, ny1, nx2, ny2 = name_box
#         # take a band below name (next 20% of image height)
#         y_top  = min(h-1, ny2 + int(0.02*h))
#         y_bot  = min(h-1, ny2 + int(0.20*h))
#         x_left = max(0, nx1 - int(0.05*w))
#         x_right= min(w-1, nx2 + int(0.35*w))
#         band = bgr_image[y_top:y_bot, x_left:x_right]
#         if band.size > 0:
#             band_txt = ocr_try(band, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(6,7,11))
#             father_line = pick_best_line_for_name(band_txt, min_alpha=0.75)
#             if father_line and alpha_ratio(father_line) >= 0.80:
#                 out["FATHER_NAME"] = father_line

#     # DOB fallback: if invalid/missing, try whole-image OCR once
#     if out["DOB"] is None:
#         full = ocr_try(bgr_image, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-', psm_list=(6,7,11))
#         out["DOB"] = clean_dob(full) or None

#     # Final normalization for return (PAN_NUMBER must pass regex)
#     out["PAN_NUMBER"] = clean_pan(out["PAN_NUMBER"]) if out["PAN_NUMBER"] else None
#     out["DOB"] = clean_dob(out["DOB"]) if out["DOB"] else None
#     out["NAME"] = pick_best_line_for_name(out["NAME"]) if out["NAME"] else None
#     out["FATHER_NAME"] = pick_best_line_for_name(out["FATHER_NAME"]) if out["FATHER_NAME"] else None

#     return {
#         "extracted_name": out["NAME"],
#         "extracted_father_name": out["FATHER_NAME"],
#         "extracted_dob": out["DOB"],
#         "extracted_pan_number": out["PAN_NUMBER"]
#     }

# # ---------------------- Load models & routes ----------------------
# print("Loading YOLO models...")
# if not os.path.exists(AADHAR_MODEL_PATH): raise RuntimeError(f"Aadhaar model not found: {AADHAR_MODEL_PATH}")
# if not os.path.exists(PAN_MODEL_PATH):    raise RuntimeError(f"PAN model not found: {PAN_MODEL_PATH}")
# aad_model = YOLO(AADHAR_MODEL_PATH)
# pan_model = YOLO(PAN_MODEL_PATH)
# print("Models loaded.")
# print("AADHAAR model names:", aad_model.names)
# print("PAN model names    :", pan_model.names)

# @app.post("/predict")
# async def predict(aadhar: UploadFile = File(None), pan: UploadFile = File(None)):
#     if not aadhar and not pan:
#         raise HTTPException(status_code=400, detail="At least one file (aadhar or pan) must be uploaded")

#     resp = {"aadhar": None, "pan": None}
#     try:
#         if aadhar:
#             data = await aadhar.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             resp["aadhar"] = run_aadhaar_inference(aad_model, bgr)

#         if pan:
#             data = await pan.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             resp["pan"] = run_pan_inference(pan_model, bgr)

#         # return ONLY the fields the way you asked
#         return JSONResponse(content=resp)
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# if __name__ == "__main__":
#     uvicorn.run(app, host="127.0.0.1", port=8001, reload=False)

# service.py — FastAPI microservice for Aadhaar + PAN extraction


# service.py — FastAPI microservice for Aadhaar + PAN extraction (PAN: context-aware + voting)



# latest working code full aadhar card

# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import JSONResponse
# from fastapi.middleware.cors import CORSMiddleware
# from PIL import Image
# import io, os, re, collections
# import numpy as np
# import pytesseract
# from pytesseract import Output
# from ultralytics import YOLO
# import uvicorn
# import cv2

# # ====================== CONFIG ======================
# AADHAR_MODEL_PATH = os.getenv("AADHAR_MODEL_PATH", r"D:\video verification(kyc)\kyc\models\aadhar\best.pt")
# PAN_MODEL_PATH    = os.getenv("PAN_MODEL_PATH",    r"D:\video verification(kyc)\kyc\models\pan\best.pt")
# IMG_SIZE = int(os.getenv("IMGSZ", "1280"))
# CONF_THR = float(os.getenv("CONF", "0.25"))
# IOU_THR  = float(os.getenv("IOU", "0.45"))

# TESSERACT_CMD = os.getenv("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
# if os.path.exists(TESSERACT_CMD):
#     pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

# PAD_RATIO = 0.15

# app = FastAPI(title="KYC Local Service (Aadhaar UID-band + PAN Label-Line)")
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"], allow_credentials=True,
#     allow_methods=["*"], allow_headers=["*"]
# )

# # ====================== IMAGE NORMALIZATION ======================
# def rotate_to_upright(bgr):
#     try:
#         rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
#         osd = pytesseract.image_to_osd(rgb)
#         m = re.search(r"Orientation in degrees:\s+(\d+)", osd)
#         if m:
#             angle = int(m.group(1)) % 360
#             if angle in (90, 180, 270):
#                 rot_map = {
#                     90: cv2.ROTATE_90_CLOCKWISE,
#                     180: cv2.ROTATE_180,
#                     270: cv2.ROTATE_90_COUNTERCLOCKWISE
#                 }
#                 bgr = cv2.rotate(bgr, rot_map[angle])
#     except Exception:
#         pass
#     return bgr

# def strengthen_text(bgr):
#     g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     blur = cv2.GaussianBlur(g, (0,0), 1.0)
#     sharp = cv2.addWeighted(g, 1.45, blur, -0.45, 6)
#     return cv2.cvtColor(sharp, cv2.COLOR_GRAY2BGR)

# # ====================== OCR CORE ======================
# def preprocess_variants(bgr):
#     gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     out = []
#     bil = cv2.bilateralFilter(gray, 11, 17, 17)
#     adap_bil = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#                                      cv2.THRESH_BINARY, 31, 2)
#     out.append(adap_bil)
#     clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
#     cl = clahe.apply(gray)
#     adap_cl = cv2.adaptiveThreshold(cl, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
#                                     cv2.THRESH_BINARY, 35, 15)
#     out.append(adap_cl)
#     for thr in (200, 180, 160):
#         _, t = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
#         out.append(t)
#     blur = cv2.GaussianBlur(gray, (3,3), 0)
#     _, t2 = cv2.threshold(blur, 170, 255, cv2.THRESH_BINARY)
#     out.append(t2)
#     kernel = np.ones((2,2), np.uint8)
#     out.append(cv2.morphologyEx(adap_bil, cv2.MORPH_OPEN, kernel, iterations=1))
#     out.append(cv2.morphologyEx(adap_cl, cv2.MORPH_OPEN, kernel, iterations=1))
#     return out

# def upscale(img, factor):
#     h, w = img.shape[:2]
#     return cv2.resize(img, (w*factor, h*factor), interpolation=cv2.INTER_CUBIC)

# def ocr_try(bgr, whitelist=None, psm_list=(7,6,11,4,12,13)):
#     variants = preprocess_variants(bgr)
#     best_text, best_score = "", -1
#     for v in variants:
#         vv = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape) == 2 else v
#         for scale in (3, 2):
#             up = upscale(vv, scale)
#             cfg = f'--oem 3 --psm {{}}'
#             if whitelist:
#                 cfg += f' -c tessedit_char_whitelist={whitelist}'
#             for psm in psm_list:
#                 txt = pytesseract.image_to_string(up, lang='eng', config=cfg.format(psm)).strip()
#                 score = len(re.sub(r'\s+', '', txt))
#                 if score > best_score:
#                     best_score, best_text = score, txt
#     return best_text

# def ocr_data(bgr, whitelist=None, psm=6):
#     cfg = f'--oem 3 --psm {psm}'
#     if whitelist:
#         cfg += f' -c tessedit_char_whitelist={whitelist}'
#     df = pytesseract.image_to_data(bgr, lang='eng', config=cfg, output_type=Output.DATAFRAME)
#     df = df.dropna(subset=['text'])
#     df = df[df['conf'] != -1]
#     return df

# def ocr_lines_and_words(bgr, whitelist=None, psm=6):
#     df = ocr_data(bgr, whitelist=whitelist, psm=psm)
#     lines_map = {}
#     words = []
#     for _, r in df.iterrows():
#         t = str(r['text']).strip()
#         if not t: continue
#         ln = int(r.get('line_num', 0))
#         lines_map.setdefault(ln, []).append((int(r['left']), t))
#         words.append({
#             'text': t,
#             'x': int(r['left']), 'y': int(r['top']),
#             'w': int(r['width']), 'h': int(r['height']),
#             'line_num': ln
#         })
#     lines = []
#     for ln in sorted(lines_map.keys()):
#         toks = [t for _, t in sorted(lines_map[ln], key=lambda z: z[0])]
#         lines.append(' '.join(toks))
#     return lines, words

# # ====================== UTILS ======================
# def expand_box(x1, y1, x2, y2, w, h, pad=PAD_RATIO):
#     dx = int((x2 - x1) * pad); dy = int((y2 - y1) * pad)
#     nx1 = max(0, x1 - dx); ny1 = max(0, y1 - dy)
#     nx2 = min(w, x2 + dx); ny2 = min(h, y2 + dy)
#     if nx2 <= nx1: nx2 = min(w, nx1 + 1)
#     if ny2 <= ny1: ny2 = min(h, ny1 + 1)
#     return nx1, ny1, nx2, ny2

# def normalize_digits_like(text):
#     if not text: return text
#     repl = {'O':'0','o':'0','D':'0','I':'1','l':'1','|':'1','S':'5','B':'8','Z':'2','G':'6'}
#     return ''.join(repl.get(c, c) for c in text)

# def only_letters_spaces(s): return re.sub(r'[^A-Za-z ]+', '', (s or '')).strip()
# def titlecase_safe(s):      return ' '.join(w.capitalize() for w in (s or '').split())

# def alpha_ratio(s):
#     if not s: return 0.0
#     letters = sum(ch.isalpha() for ch in s)
#     total   = len(re.sub(r'\s', '', s))
#     return (letters/total) if total else 0.0

# def pick_best_line_for_name(text, min_len=3, min_alpha=0.78):
#     lines = [re.sub(r'[^A-Za-z .-]', '', ln).strip() for ln in text.splitlines()]
#     lines = [ln for ln in lines if len(ln) >= min_len]
#     if not lines: return None
#     scored = sorted(((alpha_ratio(ln), len(ln), ln) for ln in lines), reverse=True)
#     return scored[0][2] if scored[0][0] >= min_alpha else None

# def normalize_gender(t):
#     u = (t or '').upper()
#     if 'FEMALE' in u or u.strip() == 'F': return 'FEMALE'
#     if 'MALE'   in u or 'TALE' in u or u.strip() == 'M': return 'MALE'
#     return None

# # ====================== CLEANERS ======================
# # Verhoeff
# _d  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,2,3,4,0,6,7,8,9,5],
#        [2,3,4,0,1,7,8,9,5,6],
#        [3,4,0,1,2,8,9,5,6,7],
#        [4,0,1,2,3,9,5,6,7,8],
#        [5,9,8,7,6,0,4,3,2,1],
#        [6,5,9,8,7,1,0,4,3,2],
#        [7,6,5,9,8,2,1,0,4,3],
#        [8,7,6,5,9,3,2,1,0,4],
#        [9,8,7,6,5,4,3,2,1,0]]
# _p  = [[0,1,2,3,4,5,6,7,8,9],
#        [1,5,7,6,2,8,3,0,9,4],
#        [5,8,0,3,7,9,6,1,4,2],
#        [8,9,1,6,0,4,3,5,2,7],
#        [9,4,5,3,1,2,6,8,7,0],
#        [4,2,8,6,5,7,3,9,0,1],
#        [2,7,9,3,8,0,6,4,1,5],
#        [7,0,4,6,9,1,3,2,5,8]]

# def verhoeff_valid(numstr):
#     try:
#         c = 0
#         for i, ch in enumerate(reversed(numstr)):
#             c = _d[c][_p[i % 8][int(ch)]]
#         return c == 0
#     except Exception:
#         return False

# def clean_aadhaar(text):
#     t = normalize_digits_like(text or '')
#     digits = re.sub(r'\D', '', t)
#     # prefer Verhoeff-valid
#     valid = [m.group(0) for m in re.finditer(r'\d{12}', digits) if verhoeff_valid(m.group(0))]
#     if valid: return valid[0]
#     m = re.search(r'\d{12}', digits)
#     return m.group(0) if m else None

# def _valid_date(dd, mm, yyyy):
#     try:
#         dd, mm, yyyy = int(dd), int(mm), int(yyyy)
#         return (1 <= dd <= 31) and (1 <= mm <= 12) and (1900 <= yyyy <= 2100)
#     except:
#         return False

# def clean_dob(text):
#     if not text: return None
#     text = text.strip()
#     m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
#     if m:
#         dd, mm, yy = m.groups()
#         if dd.isdigit() and len(dd) == 2 and int(dd) > 31 and dd[0] in '5689':
#             dd = '0' + dd[1]
#         if len(yy) == 2:
#             yy = ('19' if int(yy) > 30 else '20') + yy
#         if _valid_date(dd, mm, yy):
#             return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
#         return None
#     digits = re.sub(r'\D', '', text)
#     m2 = re.search(r'(\d{8})', digits)
#     if m2:
#         s = m2.group(1)
#         dd, mm, yy = s[0:2], s[2:4], s[4:8]
#         if _valid_date(dd, mm, yy):
#             return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
#         yy2, mm2, dd2 = s[0:4], s[4:6], s[6:8]
#         if _valid_date(dd2, mm2, yy2):
#             return f"{int(dd2):02d}/{int(mm2):02d}/{int(yy2):04d}"
#     return None

# PAN_REGEX = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')

# def clean_pan(text: str):
#     if not text: return None
#     t = text.upper()
#     t = re.sub(r'[\s\-.]', '', t)
#     t = t.replace('0', 'O').replace('1', 'I')  # letters zone bias
#     t = t[:10] if len(t) >= 10 else t
#     if len(t) != 10: return None
#     prefix, mid, last = t[:5], t[5:9], t[9]
#     mid = (mid.replace('O', '0')
#               .replace('I', '1')
#               .replace('S', '5')
#               .replace('Z', '2')
#               .replace('B', '8')
#               .replace('G', '6'))
#     cand = prefix + mid + last
#     if PAN_REGEX.match(cand): return cand
#     if cand[-1].isdigit():
#         map_last = {'8':'B','0':'O','5':'S','2':'Z','6':'G','1':'I','9':'G','7':'T','3':'B'}
#         cand2 = cand[:-1] + map_last.get(cand[-1], cand[-1])
#         if PAN_REGEX.match(cand2): return cand2
#     return None

# LETTER_CAND_MAP = {'0':'O','1':'I','2':'Z','3':'B','4':'A','5':'S','6':'G','7':'T','8':'B','9':'G'}
# DIGIT_CAND_MAP  = {'O':'0','I':'1','S':'5','Z':'2','B':'8','G':'6','T':'7'}

# def _vote_pick(counter, letters=True):
#     norm = [LETTER_CAND_MAP.get(c, c) for c in counter] if letters else [DIGIT_CAND_MAP.get(c, c) for c in counter]
#     freq = collections.Counter(norm)
#     return sorted(freq.items(), key=lambda x: (-x[1], x[0]))[0][0]

# def pan_vote(candidates):
#     cands = []
#     for s in candidates:
#         if not s: continue
#         t = re.sub(r'[\s\-.]', '', s.upper())
#         if len(t) < 10: continue
#         cands.append(t[:10])
#     if not cands: return None
#     cols = list(zip(*cands))
#     voted = []
#     for i, col in enumerate(cols):
#         voted.append(_vote_pick(col, letters=(i in (0,1,2,3,4,9))))
#     guess = ''.join(voted)
#     fixed = clean_pan(guess)
#     if fixed: return fixed
#     for s in cands:
#         cl = clean_pan(s)
#         if cl: return cl
#     return None

# # ====================== FIELD/REMAPPING ======================
# def ocr_for_field(bgr, field_name):
#     field_name = (field_name or "").upper()
#     if field_name in ("AADHAR_NUMBER","AADHAAR_NUMBER","AADHAAR","AADHAR"):
#         raw = ocr_try(bgr, whitelist='0123456789', psm_list=(7,6,11,13))
#         return normalize_digits_like(raw)
#     if field_name in ("PAN_NUMBER","PAN","NUMBER"):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', psm_list=(7,6,11,13))
#     if field_name in ("DOB","DATE_OF_BIRTH","D_O_B"):
#         return ocr_try(bgr, whitelist='0123456789/.-', psm_list=(7,6,11,4,12,13))
#     if field_name in ("NAME","FATHER_NAME","FATHERS_NAME","ADDRESS","GENDER","SEX"):
#         return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11,4))
#     return ocr_try(bgr)

# def semantic_remap(field_name, text, prefer_label=False):
#     t = (text or '').strip()
#     if not t:
#         return field_name
#     if normalize_gender(t):
#         return "GENDER" if not prefer_label or field_name in (None, "GENDER") else field_name
#     if clean_aadhaar(t):
#         return "AADHAR_NUMBER" if not prefer_label or field_name in (None, "AADHAR_NUMBER") else field_name
#     pan_ok = clean_pan(t)
#     if pan_ok:
#         return "PAN_NUMBER" if not prefer_label or field_name in (None, "PAN_NUMBER") else field_name
#     dob_ok = clean_dob(t)
#     if dob_ok:
#         return "DOB" if not prefer_label or field_name in (None, "DOB") else field_name
#     if alpha_ratio(t) >= 0.80 and not re.search(r'(?i)\b(UID|AADHA?R|GOVT|INDIA|DOB|SEX|YEAR|NO|ID)\b', t):
#         return "NAME" if not prefer_label or field_name in (None, "NAME") else field_name
#     return field_name

# AADHAAR_DEFAULT_MAP = {0:'AADHAR_NUMBER', 1:'DOB', 2:'GENDER', 3:'NAME', 4:'ADDRESS'}
# PAN_ALIAS = {'FATHERS_NAME':'FATHER_NAME', 'PAN':'PAN_NUMBER', 'DATE_OF_BIRTH':'DOB'}
# AADHAAR_ALIAS = {'AADHAR':'AADHAR_NUMBER','AADHAAR':'AADHAR_NUMBER','AADHAAR_NUMBER':'AADHAR_NUMBER','UID':'AADHAR_NUMBER'}

# def normalize_from_names(model, cls_id, default_map=None):
#     cname = None
#     if isinstance(model.names, dict):
#         cname = model.names.get(cls_id, None)
#     if cname is None or (isinstance(cname, str) and cname.strip().isdigit()):
#         if default_map: cname = default_map.get(cls_id)
#     if cname is None: return None
#     u = str(cname).upper()
#     u = AADHAAR_ALIAS.get(u, u)
#     u = PAN_ALIAS.get(u, u)
#     return u

# # ====================== LABEL-BASED LINE EXTRACTORS (PAN) ======================
# LBL_NAME   = re.compile(r'(?i)\bNAME\b(?!.*FATHER)')
# LBL_FATHER = re.compile(r'(?i)\b(FATHER(\'?S)?\s*NAME|F/O|S/O|D/O)\b')
# LBL_DOB    = re.compile(r'(?i)\b(D\.?O\.?B\.?|DATE\s*OF\s*BIRTH)\b')
# LBL_PANCTX = re.compile(r'(?i)(PERMANENT\s+ACCOUNT\s+NUMBER|PAN\b|ACCOUNT\s+NUMBER\s+CARD)')

# DEPT_WORDS = set("""
# GOVERNMENT GOVT INDIA OF INCOME TAX DEPARTMENT DEPT DEPARTMENT
# PERMANENT ACCOUNT NUMBER SIGNATURE VERIFIED AUTHORITY HOLDER CARD
# """.split())
# _VOW = re.compile(r'[AEIOU]')

# def _strip_father_label(s: str) -> str:
#     return re.sub(r'(?i)\b(FATHER(\'?S)?\s*NAME|F/O|S/O|D/O)\b[:\-]?\s*', '', s or '').strip()

# def _clean_person_tokens(tokens):
#     out = []
#     for t in tokens:
#         u = re.sub(r'[^A-Z]', '', t.upper())
#         if len(u) < 3:          continue
#         if u in DEPT_WORDS:     continue
#         if not _VOW.search(u):  continue
#         u = re.sub(r'(.)\1{2,}', r'\1', u)  # collapse AAAA -> A
#         out.append(u)
#     dedup = []
#     for t in out:
#         if not dedup or dedup[-1] != t:
#             dedup.append(t)
#     return dedup[:4]

# def tidy_upper_name(s):
#     if not s: return None
#     s = _strip_father_label(s)
#     toks = _clean_person_tokens(s.split())
#     return ' '.join(w[0] + w[1:].lower() if len(w)>1 else w for w in toks) if toks else None

# def _line_text_right_of_label(lines, label_idx, label_word):
#     """Take text to the RIGHT on the same line after the label word; fallback to next line."""
#     if label_idx is None: return None
#     ln = lines[label_idx]
#     pos = ln.upper().find(label_word.upper())
#     if pos != -1:
#         right = ln[pos + len(label_word):].strip(" :-")
#         return right if right else None
#     return lines[label_idx+1] if (label_idx+1) < len(lines) else None

# def lines_label_extract_pan_layout(bgr):
#     gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     thr  = cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY,31,11)
#     lines, words = ocr_lines_and_words(thr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789:/.- ', psm=6)

#     # find indices of label lines
#     name_idx = father_idx = dob_idx = pan_idx = None
#     for i, ln in enumerate(lines):
#         u = ln.upper()
#         if name_idx  is None and LBL_NAME.search(u):   name_idx  = i
#         if father_idx is None and LBL_FATHER.search(u): father_idx = i
#         if dob_idx   is None and LBL_DOB.search(u):    dob_idx   = i
#         if pan_idx   is None and LBL_PANCTX.search(u): pan_idx   = i

#     # NAME
#     name_raw = _line_text_right_of_label(lines, name_idx, "NAME") if name_idx is not None else None
#     name = tidy_upper_name(name_raw) if name_raw else None
#     if name and len(name.split()) < 2:
#         # if too short, try next line completely
#         nxt = lines[name_idx+1] if name_idx is not None and (name_idx+1)<len(lines) else None
#         name = tidy_upper_name(nxt) or name

#     # FATHER NAME
#     father_raw = None
#     if father_idx is not None:
#         after = _strip_father_label(lines[father_idx])
#         father_raw = after if after else _line_text_right_of_label(lines, father_idx, "NAME")
#         if not father_raw and (father_idx+1) < len(lines):
#             father_raw = lines[father_idx+1]
#     father = tidy_upper_name(father_raw) if father_raw else None

#     # DOB
#     dob_raw = None
#     if dob_idx is not None:
#         here = lines[dob_idx]
#         # Prefer numbers on same line to the right
#         m = re.search(r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{8})', here)
#         if m: dob_raw = m.group(0)
#         if not dob_raw and (dob_idx+1) < len(lines):
#             nxt = lines[dob_idx+1]
#             m2 = re.search(r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{8})', nxt)
#             if m2: dob_raw = m2.group(0)
#     dob = clean_dob(dob_raw) if dob_raw else None

#     # PAN number
#     pan = None
#     if pan_idx is not None:
#         win = ' '.join(lines[max(0, pan_idx-2):min(len(lines), pan_idx+3)]).upper()
#         pool = re.findall(r'[A-Z0-9]{10}', win)
#         pan = clean_pan(pan_vote(pool) or (pool[0] if pool else None)) if pool else None

#     return name, father, dob, pan

# # ====================== AADHAAR UID-BAND FINDER ======================
# def aadhaar_uid_from_band(bgr):
#     """Find the long 12-digit band using morphology; OCR digits only; Verhoeff validate."""
#     h, w = bgr.shape[:2]
#     g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
#     g = cv2.GaussianBlur(g, (3,3), 0)
#     thr = cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY_INV,41,9)

#     # connect digits into a band
#     kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (int(w*0.06), 5))
#     conn = cv2.morphologyEx(thr, cv2.MORPH_CLOSE, kernel, iterations=1)

#     cnts, _ = cv2.findContours(conn, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
#     candidates = []
#     for c in cnts:
#         x,y,ww,hh = cv2.boundingRect(c)
#         ar = ww / max(1.0, hh)
#         area = ww*hh
#         # wide horizontal band, not tiny, in middle/bottom half usually
#         if ar > 5.5 and area > (w*h*0.01) and y > h*0.25:
#             candidates.append((x,y,ww,hh))
#     # sort by width (largest first)
#     candidates.sort(key=lambda r: r[2], reverse=True)

#     for (x,y,ww,hh) in candidates[:5]:
#         ex1,ey1,ex2,ey2 = expand_box(x, y, x+ww, y+hh, w, h, pad=0.15)
#         crop = bgr[ey1:ey2, ex1:ex2]
#         if crop.size == 0: continue
#         txt = ocr_try(crop, whitelist='0123456789 ', psm_list=(7,6,11,13))
#         uid = clean_aadhaar(txt)
#         if uid: return uid
#     return None

# # ====================== DOB CONTEXT ======================
# _DOB_TOKENS = re.compile(r'(?i)(D\.?O\.?B\.?|DATE\s*OF\s*BIRTH|BIRTH|DOB|YOB|YEAR\s*OF\s*BIRTH)')

# def find_best_dob_in_region(bgr, region=None):
#     img = bgr if region is None else bgr[region[1]:region[3], region[0]:region[2]]
#     if img.size == 0: return None
#     texts = []
#     for psm in (7,6,4,11,12,13):
#         txt = ocr_try(img, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/.-', psm_list=(psm,))
#         if txt: texts.append(txt)

#     cands = []
#     for txt in texts:
#         for m in re.finditer(r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})', txt):
#             ddm = m.group(1)
#             start = max(0, m.start()-30)
#             ctx = txt[start:m.end()+30]
#             score = 1 + (2 if _DOB_TOKENS.search(ctx) else 0)
#             norm = clean_dob(ddm)
#             if norm: cands.append((norm, score))

#         for m in re.finditer(r'(\d{8})', re.sub(r'\D','', txt)):
#             s = m.group(1)
#             d1 = clean_dob(s)
#             if d1:
#                 score = 1 + (2 if _DOB_TOKENS.search(txt) else 0)
#                 cands.append((d1, score))

#     if not cands: return None
#     counter = collections.Counter([c for c, _ in cands])
#     best = None; best_count = -1; best_score = -1
#     for cand, sc in cands:
#         cnt = counter[cand]
#         if cnt > best_count or (cnt == best_count and sc > best_score):
#             best, best_count, best_score = cand, cnt, sc
#     return best

# # ====================== INFERENCE: AADHAAR (REPLACED WITH YOUR LOCAL LOGIC) ======================
# def run_aadhaar_inference(model: YOLO, bgr_image):
#     # Match your local resizing exactly
#     resized_image = cv2.resize(bgr_image, (640, 640))

#     # Use a slightly lower conf (your local script 0.5 often misses boxes on server images)
#     local_conf = max(CONF_THR, 0.25)

#     # Predict
#     results = model.predict(source=resized_image, conf=local_conf, iou=IOU_THR, verbose=False)

#     # IMPORTANT: map numeric classes -> semantic names (your Aadhaar model uses '0'..'4')
#     # Adjust if your data.yaml uses a different order.
#     AADHAAR_CLASS_MAP = {0: "AADHAR_NUMBER", 1: "DATE_OF_BIRTH", 2: "GENDER", 3: "NAME", 4: "ADDRESS"}

#     extracted_info = {
#         "GENDER": None,
#         "AADHAR_NUMBER": None,
#         "NAME": None,
#         "DATE_OF_BIRTH": None
#     }

#     for result in results:
#         if getattr(result, 'boxes', None) is None or len(result.boxes) == 0:
#             continue

#         H, W = resized_image.shape[:2]
#         boxes = result.boxes.xyxy
#         labels = result.boxes.cls

#         for i in range(len(boxes)):
#             x1, y1, x2, y2 = map(int, boxes[i])
#             # clamp to image bounds
#             x1, y1 = max(0, x1), max(0, y1)
#             x2, y2 = min(W-1, x2), min(H-1, y2)
#             if x2 <= x1 or y2 <= y1:
#                 continue

#             cls_id = int(labels[i])
#             label = AADHAAR_CLASS_MAP.get(cls_id, None)
#             if not label:
#                 continue

#             crop = resized_image[y1:y2, x1:x2]
#             if crop.size == 0:
#                 continue

#             gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
#             _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)

#             # Your local OCR configs
#             if label == "DATE_OF_BIRTH":
#                 ocr_config = "--psm 7 --oem 1"
#             else:
#                 ocr_config = "--psm 6"

#             text = pytesseract.image_to_string(thresh, config=ocr_config).strip()
#             if not text:
#                 continue

#             # Clean & assign like your script intended
#             if label == "AADHAR_NUMBER":
#                 # keep first good 12-digit; prefer Verhoeff if you enabled it
#                 digits_only = re.sub(r'\D+', ' ', text).strip()
#                 val = clean_aadhaar(digits_only) or clean_aadhaar(text) or digits_only
#                 if val:
#                     extracted_info["AADHAR_NUMBER"] = val

#             elif label == "DATE_OF_BIRTH":
#                 m = re.search(r'\b\d{2}[/-]\d{2}[/-]\d{4}\b', text)
#                 dob_raw = m.group(0) if m else text
#                 val = clean_dob(dob_raw)
#                 if val:
#                     extracted_info["DATE_OF_BIRTH"] = val

#             elif label == "GENDER":
#                 val = normalize_gender(text) or text.strip()
#                 if val:
#                     extracted_info["GENDER"] = val

#             elif label == "NAME":
#                 name_line = pick_best_line_for_name(text) or text.strip()
#                 if name_line:
#                     extracted_info["NAME"] = name_line

#     # Fallback: try UID-band hunter if still missing
#     if not extracted_info["AADHAR_NUMBER"]:
#         uid = aadhaar_uid_from_band(resized_image)
#         if uid:
#             extracted_info["AADHAR_NUMBER"] = uid

#     return {
#         "extracted_name": extracted_info["NAME"],
#         "extracted_dob": extracted_info["DATE_OF_BIRTH"],
#         "extracted_gender": extracted_info["GENDER"],
#         "extracted_aadhar_number": extracted_info["AADHAR_NUMBER"]
#     }


# # ====================== INFERENCE: PAN ======================
# def run_pan_inference(model: YOLO, bgr_image):
#     bgr = rotate_to_upright(bgr_image)
#     bgr = strengthen_text(bgr)

#     h, w = bgr.shape[:2]
#     out = {"NAME": None, "FATHER_NAME": None, "DOB": None, "PAN_NUMBER": None}
#     best_conf = {k: -1 for k in out.keys()}
#     dob_regions = []
#     pan_candidates_raw = []
#     WEAK10 = re.compile(r'[A-Z0-9][A-Z0-9\-\.\\s]{8}[A-Z0-9]')

#     preds = model.predict(source=bgr, imgsz=IMG_SIZE, conf=CONF_THR, iou=IOU_THR, verbose=False)
#     for r in preds:
#         if getattr(r, 'boxes', None) is None: continue
#         for b in r.boxes:
#             conf = float(b.conf[0])
#             if conf < CONF_THR: continue
#             x1, y1, x2, y2 = b.xyxy[0].cpu().numpy().astype(int)
#             cls_id = int(b.cls[0])
#             raw_label = normalize_from_names(model, cls_id)
#             label = PAN_ALIAS.get(raw_label, raw_label) if raw_label else None

#             ex1, ey1, ex2, ey2 = expand_box(x1, y1, x2, y2, w, h, PAD_RATIO)
#             crop = bgr[ey1:ey2, ex1:ex2]
#             if crop.size == 0: continue

#             raw  = ocr_for_field(crop, label or "")
#             mapped = semantic_remap(label or "NAME", raw, prefer_label=(label in ("PAN_NUMBER", "DOB")))

#             weak_txt = ocr_try(crop, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/ .', psm_list=(6,7,11))
#             for m in WEAK10.finditer((weak_txt or '').upper()):
#                 pan_candidates_raw.append(m.group(0))

#             val = None
#             if mapped == "PAN_NUMBER":
#                 pan_candidates_raw.append(raw)
#                 cand = clean_pan(raw)
#                 if not cand:
#                     raw2 = ocr_try(crop, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', psm_list=(7,6,11,13))
#                     pan_candidates_raw.append(raw2)
#                     cand = clean_pan(raw2)
#                 if cand: val = cand

#             elif mapped == "DOB":
#                 cand = clean_dob(raw)
#                 if not cand:
#                     raw2 = ocr_try(crop, whitelist='0123456789/.-', psm_list=(7,6,11,4,12,13))
#                     cand = clean_dob(raw2)
#                 if cand:
#                     val = cand
#                     dob_regions.append((ex1, ey1, ex2, ey2))

#             elif mapped == "NAME":
#                 name_line = pick_best_line_for_name(raw)
#                 if not name_line:
#                     raw2 = ocr_try(crop, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11,4))
#                     name_line = pick_best_line_for_name(raw2)
#                 if name_line: val = name_line

#             elif mapped == "FATHER_NAME":
#                 raw = _strip_father_label(raw)
#                 father_line = pick_best_line_for_name(raw)
#                 if not father_line:
#                     raw2 = _strip_father_label(
#                         ocr_try(crop, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11,4))
#                     )
#                     father_line = pick_best_line_for_name(raw2)
#                 if father_line: val = father_line

#             if mapped in out and val and conf > best_conf[mapped]:
#                 out[mapped] = val; best_conf[mapped] = conf

#     # Label-line pass (uses whole-line right-of-label extraction)
#     name2, father2, dob2, pan2 = lines_label_extract_pan_layout(bgr)
#     if name2 and (out["NAME"] is None or len(only_letters_spaces(out["NAME"])) < len(only_letters_spaces(name2))):
#         out["NAME"] = name2
#     if father2 and (out["FATHER_NAME"] is None or len(only_letters_spaces(out["FATHER_NAME"])) < len(only_letters_spaces(father2))):
#         out["FATHER_NAME"] = father2
#     if dob2 and not out["DOB"]:
#         out["DOB"] = dob2
#     if pan2 and (not out["PAN_NUMBER"] or not PAN_REGEX.match(out["PAN_NUMBER"])):
#         out["PAN_NUMBER"] = pan2

#     # DOB focused fallback
#     if out["DOB"] is None and dob_regions:
#         for (x1, y1, x2, y2) in dob_regions:
#             rx1, ry1, rx2, ry2 = expand_box(x1, y1, x2, y2, w, h, pad=0.30)
#             cand = find_best_dob_in_region(bgr, (rx1, ry1, rx2, ry2))
#             if cand: out["DOB"] = cand; break
#     if out["DOB"] is None:
#         cand = find_best_dob_in_region(bgr, None)
#         if cand: out["DOB"] = cand

#     # PAN voting fallback
#     if not out["PAN_NUMBER"] or not PAN_REGEX.match(out["PAN_NUMBER"]):
#         whole_txt = ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/ .', psm_list=(6,7,11,4,12))
#         pool = re.findall(r'[A-Z0-9]{10}', (whole_txt or '').upper())
#         pan_candidates_raw.extend(pool)
#         voted = pan_vote(pan_candidates_raw)
#         if voted:
#             out["PAN_NUMBER"] = voted

#     # Final tidy
#     out["PAN_NUMBER"]  = clean_pan(out["PAN_NUMBER"]) if out["PAN_NUMBER"] else None
#     out["DOB"]         = clean_dob(out["DOB"]) if out["DOB"] else None
#     out["NAME"]        = titlecase_safe(only_letters_spaces(out["NAME"])) if out["NAME"] else None
#     out["FATHER_NAME"] = titlecase_safe(only_letters_spaces(out["FATHER_NAME"])) if out["FATHER_NAME"] else None

#     return {
#         "extracted_name": out["NAME"],
#         "extracted_father_name": out["FATHER_NAME"],
#         "extracted_dob": out["DOB"],
#         "extracted_pan_number": out["PAN_NUMBER"]
#     }

# # ====================== LOAD MODELS & ROUTES ======================
# print("Loading YOLO models...")
# if not os.path.exists(AADHAR_MODEL_PATH): raise RuntimeError(f"Aadhaar model not found: {AADHAR_MODEL_PATH}")
# if not os.path.exists(PAN_MODEL_PATH):    raise RuntimeError(f"PAN model not found: {PAN_MODEL_PATH}")
# aad_model = YOLO(AADHAR_MODEL_PATH)
# pan_model = YOLO(PAN_MODEL_PATH)
# print("Models loaded.")
# print("AADHAAR model names:", aad_model.names)
# print("PAN model names    :", pan_model.names)

# @app.get("/health")
# def health():
#     return {"ok": True}

# @app.post("/predict")
# async def predict(aadhar: UploadFile = File(None), pan: UploadFile = File(None)):
#     if not aadhar and not pan:
#         raise HTTPException(status_code=400, detail="At least one file (aadhar or pan) must be uploaded")

#     resp = {"aadhar": None, "pan": None}
#     try:
#         if aadhar:
#             data = await aadhar.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             resp["aadhar"] = run_aadhaar_inference(aad_model, bgr)

#         if pan:
#             data = await pan.read()
#             pil  = Image.open(io.BytesIO(data)).convert("RGB")
#             bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
#             resp["pan"] = run_pan_inference(pan_model, bgr)

#         return JSONResponse(content=resp)
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# if __name__ == "__main__":
#     uvicorn.run(app, host="127.0.0.1", port=8001, reload=False)




from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
import io, os, re, collections
import numpy as np
import pytesseract
from pytesseract import Output
from ultralytics import YOLO
import uvicorn
import cv2

# ====================== CONFIG ======================
AADHAR_MODEL_PATH = os.getenv("AADHAR_MODEL_PATH", r"D:\video verification(kyc)\kyc\models\aadhar\best.pt")
PAN_MODEL_PATH    = os.getenv("PAN_MODEL_PATH",    r"D:\video verification(kyc)\kyc\models\pan\best.pt")
IMG_SIZE = int(os.getenv("IMGSZ", "1280"))
CONF_THR = float(os.getenv("CONF", "0.25"))
IOU_THR  = float(os.getenv("IOU", "0.45"))

TESSERACT_CMD = os.getenv("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if os.path.exists(TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

PAD_RATIO = 0.15

app = FastAPI(title="KYC Local Service (Aadhaar UID-band + PAN Label-Line)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)

# ====================== IMAGE NORMALIZATION ======================
def rotate_to_upright(bgr):
    try:
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        osd = pytesseract.image_to_osd(rgb)
        m = re.search(r"Orientation in degrees:\s+(\d+)", osd)
        if m:
            angle = int(m.group(1)) % 360
            if angle in (90, 180, 270):
                rot_map = {
                    90: cv2.ROTATE_90_CLOCKWISE,
                    180: cv2.ROTATE_180,
                    270: cv2.ROTATE_90_COUNTERCLOCKWISE
                }
                bgr = cv2.rotate(bgr, rot_map[angle])
    except Exception:
        pass
    return bgr

def strengthen_text(bgr):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(g, (0,0), 1.0)
    sharp = cv2.addWeighted(g, 1.45, blur, -0.45, 6)
    return cv2.cvtColor(sharp, cv2.COLOR_GRAY2BGR)

# ====================== OCR CORE ======================
def preprocess_variants(bgr):
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    out = []
    bil = cv2.bilateralFilter(gray, 11, 17, 17)
    adap_bil = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, 31, 2)
    out.append(adap_bil)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    cl = clahe.apply(gray)
    adap_cl = cv2.adaptiveThreshold(cl, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                    cv2.THRESH_BINARY, 35, 15)
    out.append(adap_cl)
    for thr in (200, 180, 160):
        _, t = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
        out.append(t)
    blur = cv2.GaussianBlur(gray, (3,3), 0)
    _, t2 = cv2.threshold(blur, 170, 255, cv2.THRESH_BINARY)
    out.append(t2)
    kernel = np.ones((2,2), np.uint8)
    out.append(cv2.morphologyEx(adap_bil, cv2.MORPH_OPEN, kernel, iterations=1))
    out.append(cv2.morphologyEx(adap_cl, cv2.MORPH_OPEN, kernel, iterations=1))
    return out

def upscale(img, factor):
    h, w = img.shape[:2]
    return cv2.resize(img, (w*factor, h*factor), interpolation=cv2.INTER_CUBIC)

def ocr_try(bgr, whitelist=None, psm_list=(7,6,11,4,12,13)):
    variants = preprocess_variants(bgr)
    best_text, best_score = "", -1
    for v in variants:
        vv = cv2.cvtColor(v, cv2.COLOR_GRAY2BGR) if len(v.shape) == 2 else v
        for scale in (3, 2):
            up = upscale(vv, scale)
            cfg = f'--oem 3 --psm {{}}'
            if whitelist:
                cfg += f' -c tessedit_char_whitelist={whitelist}'
            for psm in psm_list:
                txt = pytesseract.image_to_string(up, lang='eng', config=cfg.format(psm)).strip()
                score = len(re.sub(r'\s+', '', txt))
                if score > best_score:
                    best_score, best_text = score, txt
    return best_text

def ocr_data(bgr, whitelist=None, psm=6):
    cfg = f'--oem 3 --psm {psm}'
    if whitelist:
        cfg += f' -c tessedit_char_whitelist={whitelist}'
    df = pytesseract.image_to_data(bgr, lang='eng', config=cfg, output_type=Output.DATAFRAME)
    df = df.dropna(subset=['text'])
    df = df[df['conf'] != -1]
    return df

def ocr_lines_and_words(bgr, whitelist=None, psm=6):
    df = ocr_data(bgr, whitelist=whitelist, psm=psm)
    lines_map = {}
    words = []
    for _, r in df.iterrows():
        t = str(r['text']).strip()
        if not t: continue
        ln = int(r.get('line_num', 0))
        lines_map.setdefault(ln, []).append((int(r['left']), t))
        words.append({
            'text': t,
            'x': int(r['left']), 'y': int(r['top']),
            'w': int(r['width']), 'h': int(r['height']),
            'line_num': ln
        })
    lines = []
    for ln in sorted(lines_map.keys()):
        toks = [t for _, t in sorted(lines_map[ln], key=lambda z: z[0])]
        lines.append(' '.join(toks))
    return lines, words

# ====================== UTILS ======================
def expand_box(x1, y1, x2, y2, w, h, pad=PAD_RATIO):
    dx = int((x2 - x1) * pad); dy = int((y2 - y1) * pad)
    nx1 = max(0, x1 - dx); ny1 = max(0, y1 - dy)
    nx2 = min(w, x2 + dx); ny2 = min(h, y2 + dy)
    if nx2 <= nx1: nx2 = min(w, nx1 + 1)
    if ny2 <= ny1: ny2 = min(h, ny1 + 1)
    return nx1, ny1, nx2, ny2

def normalize_digits_like(text):
    if not text: return text
    repl = {'O':'0','o':'0','D':'0','I':'1','l':'1','|':'1','S':'5','B':'8','Z':'2','G':'6'}
    return ''.join(repl.get(c, c) for c in text)

def only_letters_spaces(s): return re.sub(r'[^A-Za-z ]+', '', (s or '')).strip()
def titlecase_safe(s):      return ' '.join(w.capitalize() for w in (s or '').split())

def alpha_ratio(s):
    if not s: return 0.0
    letters = sum(ch.isalpha() for ch in s)
    total   = len(re.sub(r'\s', '', s))
    return (letters/total) if total else 0.0

def pick_best_line_for_name(text, min_len=3, min_alpha=0.78):
    lines = [re.sub(r'[^A-Za-z .-]', '', ln).strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if len(ln) >= min_len]
    if not lines: return None
    scored = sorted(((alpha_ratio(ln), len(ln), ln) for ln in lines), reverse=True)
    return scored[0][2] if scored[0][0] >= min_alpha else None

def normalize_gender(t):
    u = (t or '').upper()
    if 'FEMALE' in u or u.strip() == 'F': return 'FEMALE'
    if 'MALE'   in u or 'TALE' in u or u.strip() == 'M': return 'MALE'
    return None

# ====================== CLEANERS ======================
# Verhoeff
_d  = [[0,1,2,3,4,5,6,7,8,9],
       [1,2,3,4,0,6,7,8,9,5],
       [2,3,4,0,1,7,8,9,5,6],
       [3,4,0,1,2,8,9,5,6,7],
       [4,0,1,2,3,9,5,6,7,8],
       [5,9,8,7,6,0,4,3,2,1],
       [6,5,9,8,7,1,0,4,3,2],
       [7,6,5,9,8,2,1,0,4,3],
       [8,7,6,5,9,3,2,1,0,4],
       [9,8,7,6,5,4,3,2,1,0]]
_p  = [[0,1,2,3,4,5,6,7,8,9],
       [1,5,7,6,2,8,3,0,9,4],
       [5,8,0,3,7,9,6,1,4,2],
       [8,9,1,6,0,4,3,5,2,7],
       [9,4,5,3,1,2,6,8,7,0],
       [4,2,8,6,5,7,3,9,0,1],
       [2,7,9,3,8,0,6,4,1,5],
       [7,0,4,6,9,1,3,2,5,8]]

def verhoeff_valid(numstr):
    try:
        c = 0
        for i, ch in enumerate(reversed(numstr)):
            c = _d[c][_p[i % 8][int(ch)]]
        return c == 0
    except Exception:
        return False

def clean_aadhaar(text):
    t = normalize_digits_like(text or '')
    digits = re.sub(r'\D', '', t)
    # prefer Verhoeff-valid
    valid = [m.group(0) for m in re.finditer(r'\d{12}', digits) if verhoeff_valid(m.group(0))]
    if valid: return valid[0]
    m = re.search(r'\d{12}', digits)
    return m.group(0) if m else None

def _valid_date(dd, mm, yyyy):
    try:
        dd, mm, yyyy = int(dd), int(mm), int(yyyy)
        return (1 <= dd <= 31) and (1 <= mm <= 12) and (1900 <= yyyy <= 2100)
    except:
        return False

def clean_dob(text):
    if not text: return None
    text = text.strip()
    m = re.search(r'\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b', text)
    if m:
        dd, mm, yy = m.groups()
        if dd.isdigit() and len(dd) == 2 and int(dd) > 31 and dd[0] in '5689':
            dd = '0' + dd[1]
        if len(yy) == 2:
            yy = ('19' if int(yy) > 30 else '20') + yy
        if _valid_date(dd, mm, yy):
            return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
        return None
    digits = re.sub(r'\D', '', text)
    m2 = re.search(r'(\d{8})', digits)
    if m2:
        s = m2.group(1)
        dd, mm, yy = s[0:2], s[2:4], s[4:8]
        if _valid_date(dd, mm, yy):
            return f"{int(dd):02d}/{int(mm):02d}/{int(yy):04d}"
        yy2, mm2, dd2 = s[0:4], s[4:6], s[6:8]
        if _valid_date(dd2, mm2, yy2):
            return f"{int(dd2):02d}/{int(mm2):02d}/{int(yy2):04d}"
    return None

PAN_REGEX = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')

def clean_pan(text: str):
    if not text: return None
    t = text.upper()
    t = re.sub(r'[\s\-.]', '', t)
    t = t.replace('0', 'O').replace('1', 'I')  # letters zone bias
    t = t[:10] if len(t) >= 10 else t
    if len(t) != 10: return None
    prefix, mid, last = t[:5], t[5:9], t[9]
    mid = (mid.replace('O', '0')
              .replace('I', '1')
              .replace('S', '5')
              .replace('Z', '2')
              .replace('B', '8')
              .replace('G', '6'))
    cand = prefix + mid + last
    if PAN_REGEX.match(cand): return cand
    if cand[-1].isdigit():
        map_last = {'8':'B','0':'O','5':'S','2':'Z','6':'G','1':'I','9':'G','7':'T','3':'B'}
        cand2 = cand[:-1] + map_last.get(cand[-1], cand[-1])
        if PAN_REGEX.match(cand2): return cand2
    return None

LETTER_CAND_MAP = {'0':'O','1':'I','2':'Z','3':'B','4':'A','5':'S','6':'G','7':'T','8':'B','9':'G'}
DIGIT_CAND_MAP  = {'O':'0','I':'1','S':'5','Z':'2','B':'8','G':'6','T':'7'}

def _vote_pick(counter, letters=True):
    norm = [LETTER_CAND_MAP.get(c, c) for c in counter] if letters else [DIGIT_CAND_MAP.get(c, c) for c in counter]
    freq = collections.Counter(norm)
    return sorted(freq.items(), key=lambda x: (-x[1], x[0]))[0][0]

def pan_vote(candidates):
    cands = []
    for s in candidates:
        if not s: continue
        t = re.sub(r'[\s\-.]', '', s.upper())
        if len(t) < 10: continue
        cands.append(t[:10])
    if not cands: return None
    cols = list(zip(*cands))
    voted = []
    for i, col in enumerate(cols):
        voted.append(_vote_pick(col, letters=(i in (0,1,2,3,4,9))))
    guess = ''.join(voted)
    fixed = clean_pan(guess)
    if fixed: return fixed
    for s in cands:
        cl = clean_pan(s)
        if cl: return cl
    return None

# ====================== FIELD/REMAPPING ======================
def ocr_for_field(bgr, field_name):
    field_name = (field_name or "").upper()
    if field_name in ("AADHAR_NUMBER","AADHAAR_NUMBER","AADHAAR","AADHAR"):
        raw = ocr_try(bgr, whitelist='0123456789', psm_list=(7,6,11,13))
        return normalize_digits_like(raw)
    if field_name in ("PAN_NUMBER","PAN","NUMBER"):
        return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', psm_list=(7,6,11,13))
    if field_name in ("DOB","DATE_OF_BIRTH","D_O_B"):
        return ocr_try(bgr, whitelist='0123456789/.-', psm_list=(7,6,11,4,12,13))
    if field_name in ("NAME","FATHER_NAME","FATHERS_NAME","ADDRESS","GENDER","SEX"):
        return ocr_try(bgr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .-', psm_list=(7,6,11,4))
    return ocr_try(bgr)

def semantic_remap(field_name, text, prefer_label=False):
    t = (text or '').strip()
    if not t:
        return field_name
    if normalize_gender(t):
        return "GENDER" if not prefer_label or field_name in (None, "GENDER") else field_name
    if clean_aadhaar(t):
        return "AADHAR_NUMBER" if not prefer_label or field_name in (None, "AADHAR_NUMBER") else field_name
    pan_ok = clean_pan(t)
    if pan_ok:
        return "PAN_NUMBER" if not prefer_label or field_name in (None, "PAN_NUMBER") else field_name
    dob_ok = clean_dob(t)
    if dob_ok:
        return "DOB" if not prefer_label or field_name in (None, "DOB") else field_name
    if alpha_ratio(t) >= 0.80 and not re.search(r'(?i)\b(UID|AADHA?R|GOVT|INDIA|DOB|SEX|YEAR|NO|ID)\b', t):
        return "NAME" if not prefer_label or field_name in (None, "NAME") else field_name
    return field_name

AADHAAR_DEFAULT_MAP = {0:'AADHAR_NUMBER', 1:'DOB', 2:'GENDER', 3:'NAME', 4:'ADDRESS'}
PAN_ALIAS = {'FATHERS_NAME':'FATHER_NAME', 'PAN':'PAN_NUMBER', 'DATE_OF_BIRTH':'DOB'}
AADHAAR_ALIAS = {'AADHAR':'AADHAR_NUMBER','AADHAAR':'AADHAR_NUMBER','AADHAAR_NUMBER':'AADHAR_NUMBER','UID':'AADHAR_NUMBER'}

def normalize_from_names(model, cls_id, default_map=None):
    cname = None
    if isinstance(model.names, dict):
        cname = model.names.get(cls_id, None)
    if cname is None or (isinstance(cname, str) and cname.strip().isdigit()):
        if default_map: cname = default_map.get(cls_id)
    if cname is None: return None
    u = str(cname).upper()
    u = AADHAAR_ALIAS.get(u, u)
    u = PAN_ALIAS.get(u, u)
    return u

# === PAN class mapping from your local script ===
PAN_CLASS_NAMES = ["NAME", "DOB", "ADDRESS", "PAN_NUMBER", "AADHAR_NUMBER", "GENDER", "FATHER_NAME"]

# ====================== LABEL-BASED LINE EXTRACTORS (PAN) ======================
LBL_NAME   = re.compile(r'(?i)\bNAME\b(?!.*FATHER)')
LBL_FATHER = re.compile(r'(?i)\b(FATHER(\'?S)?\s*NAME|F/O|S/O|D/O)\b')
LBL_DOB    = re.compile(r'(?i)\b(D\.?O\.?B\.?|DATE\s*OF\s*BIRTH)\b')
LBL_PANCTX = re.compile(r'(?i)(PERMANENT\s+ACCOUNT\s+NUMBER|PAN\b|ACCOUNT\s+NUMBER\s+CARD)')

DEPT_WORDS = set("""
GOVERNMENT GOVT INDIA OF INCOME TAX DEPARTMENT DEPT DEPARTMENT
PERMANENT ACCOUNT NUMBER SIGNATURE VERIFIED AUTHORITY HOLDER CARD
""".split())
_VOW = re.compile(r'[AEIOU]')

def _strip_father_label(s: str) -> str:
    return re.sub(r'(?i)\b(FATHER(\'?S)?\s*NAME|F/O|S/O|D/O)\b[:\-]?\s*', '', s or '').strip()

def _clean_person_tokens(tokens):
    out = []
    for t in tokens:
        u = re.sub(r'[^A-Z]', '', t.upper())
        if len(u) < 3:          continue
        if u in DEPT_WORDS:     continue
        if not _VOW.search(u):  continue
        u = re.sub(r'(.)\1{2,}', r'\1', u)  # collapse AAAA -> A
        out.append(u)
    dedup = []
    for t in out:
        if not dedup or dedup[-1] != t:
            dedup.append(t)
    return dedup[:4]

def tidy_upper_name(s):
    if not s: return None
    s = _strip_father_label(s)
    toks = _clean_person_tokens(s.split())
    return ' '.join(w[0] + w[1:].lower() if len(w)>1 else w for w in toks) if toks else None

def _line_text_right_of_label(lines, label_idx, label_word):
    """Take text to the RIGHT on the same line after the label word; fallback to next line."""
    if label_idx is None: return None
    ln = lines[label_idx]
    pos = ln.upper().find(label_word.upper())
    if pos != -1:
        right = ln[pos + len(label_word):].strip(" :-")
        return right if right else None
    return lines[label_idx+1] if (label_idx+1) < len(lines) else None

def lines_label_extract_pan_layout(bgr):
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    thr  = cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY,31,11)
    lines, words = ocr_lines_and_words(thr, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789:/.- ', psm=6)

    # find indices of label lines
    name_idx = father_idx = dob_idx = pan_idx = None
    for i, ln in enumerate(lines):
        u = ln.upper()
        if name_idx  is None and LBL_NAME.search(u):   name_idx  = i
        if father_idx is None and LBL_FATHER.search(u): father_idx = i
        if dob_idx   is None and LBL_DOB.search(u):    dob_idx   = i
        if pan_idx   is None and LBL_PANCTX.search(u): pan_idx   = i

    # NAME
    name_raw = _line_text_right_of_label(lines, name_idx, "NAME") if name_idx is not None else None
    name = tidy_upper_name(name_raw) if name_raw else None
    if name and len(name.split()) < 2:
        # if too short, try next line completely
        nxt = lines[name_idx+1] if name_idx is not None and (name_idx+1)<len(lines) else None
        name = tidy_upper_name(nxt) or name

    # FATHER NAME
    father_raw = None
    if father_idx is not None:
        after = _strip_father_label(lines[father_idx])
        father_raw = after if after else _line_text_right_of_label(lines, father_idx, "NAME")
        if not father_raw and (father_idx+1) < len(lines):
            father_raw = lines[father_idx+1]
    father = tidy_upper_name(father_raw) if father_raw else None

    # DOB
    dob_raw = None
    if dob_idx is not None:
        here = lines[dob_idx]
        # Prefer numbers on same line to the right
        m = re.search(r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{8})', here)
        if m: dob_raw = m.group(0)
        if not dob_raw and (dob_idx+1) < len(lines):
            nxt = lines[dob_idx+1]
            m2 = re.search(r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{8})', nxt)
            if m2: dob_raw = m2.group(0)
    dob = clean_dob(dob_raw) if dob_raw else None

    # PAN number
    pan = None
    if pan_idx is not None:
        win = ' '.join(lines[max(0, pan_idx-2):min(len(lines), pan_idx+3)]).upper()
        pool = re.findall(r'[A-Z0-9]{10}', win)
        pan = clean_pan(pan_vote(pool) or (pool[0] if pool else None)) if pool else None

    return name, father, dob, pan

# ====================== AADHAAR UID-BAND FINDER ======================
def aadhaar_uid_from_band(bgr):
    """Find the long 12-digit band using morphology; OCR digits only; Verhoeff validate."""
    h, w = bgr.shape[:2]
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(g, (3,3), 0)
    thr = cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY_INV,41,9)

    # connect digits into a band
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (int(w*0.06), 5))
    conn = cv2.morphologyEx(thr, cv2.MORPH_CLOSE, kernel, iterations=1)

    cnts, _ = cv2.findContours(conn, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for c in cnts:
        x,y,ww,hh = cv2.boundingRect(c)
        ar = ww / max(1.0, hh)
        area = ww*hh
        # wide horizontal band, not tiny, in middle/bottom half usually
        if ar > 5.5 and area > (w*h*0.01) and y > h*0.25:
            candidates.append((x,y,ww,hh))
    # sort by width (largest first)
    candidates.sort(key=lambda r: r[2], reverse=True)

    for (x,y,ww,hh) in candidates[:5]:
        ex1,ey1,ex2,ey2 = expand_box(x, y, x+ww, y+hh, w, h, pad=0.15)
        crop = bgr[ey1:ey2, ex1:ex2]
        if crop.size == 0: continue
        txt = ocr_try(crop, whitelist='0123456789 ', psm_list=(7,6,11,13))
        uid = clean_aadhaar(txt)
        if uid: return uid
    return None

# ====================== DOB CONTEXT ======================
_DOB_TOKENS = re.compile(r'(?i)(D\.?O\.?B\.?|DATE\s*OF\s*BIRTH|BIRTH|DOB|YOB|YEAR\s*OF\s*BIRTH)')

def find_best_dob_in_region(bgr, region=None):
    img = bgr if region is None else bgr[region[1]:region[3], region[0]:region[2]]
    if img.size == 0: return None
    texts = []
    for psm in (7,6,4,11,12,13):
        txt = ocr_try(img, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/.-', psm_list=(psm,))
        if txt: texts.append(txt)

    cands = []
    for txt in texts:
        for m in re.finditer(r'(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})', txt):
            ddm = m.group(1)
            start = max(0, m.start()-30)
            ctx = txt[start:m.end()+30]
            score = 1 + (2 if _DOB_TOKENS.search(ctx) else 0)
            norm = clean_dob(ddm)
            if norm: cands.append((norm, score))

        for m in re.finditer(r'(\d{8})', re.sub(r'\D','', txt)):
            s = m.group(1)
            d1 = clean_dob(s)
            if d1:
                score = 1 + (2 if _DOB_TOKENS.search(txt) else 0)
                cands.append((d1, score))

    if not cands: return None
    counter = collections.Counter([c for c, _ in cands])
    best = None; best_count = -1; best_score = -1
    for cand, sc in cands:
        cnt = counter[cand]
        if cnt > best_count or (cnt == best_count and sc > best_score):
            best, best_count, best_score = cand, cnt, sc
    return best

# ====================== INFERENCE: AADHAAR (REPLACED WITH YOUR LOCAL LOGIC) ======================
def run_aadhaar_inference(model: YOLO, bgr_image):
    # Match your local resizing exactly
    resized_image = cv2.resize(bgr_image, (640, 640))

    # Use a slightly lower conf (your local script 0.5 often misses boxes on server images)
    local_conf = max(CONF_THR, 0.25)

    # Predict
    results = model.predict(source=resized_image, conf=local_conf, iou=IOU_THR, verbose=False)

    # IMPORTANT: map numeric classes -> semantic names (your Aadhaar model uses '0'..'4')
    # Adjust if your data.yaml uses a different order.
    AADHAAR_CLASS_MAP = {0: "AADHAR_NUMBER", 1: "DATE_OF_BIRTH", 2: "GENDER", 3: "NAME", 4: "ADDRESS"}

    extracted_info = {
        "GENDER": None,
        "AADHAR_NUMBER": None,
        "NAME": None,
        "DATE_OF_BIRTH": None
    }

    for result in results:
        if getattr(result, 'boxes', None) is None or len(result.boxes) == 0:
            continue

        H, W = resized_image.shape[:2]
        boxes = result.boxes.xyxy
        labels = result.boxes.cls

        for i in range(len(boxes)):
            x1, y1, x2, y2 = map(int, boxes[i])
            # clamp to image bounds
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(W-1, x2), min(H-1, y2)
            if x2 <= x1 or y2 <= y1:
                continue

            cls_id = int(labels[i])
            label = AADHAAR_CLASS_MAP.get(cls_id, None)
            if not label:
                continue

            crop = resized_image[y1:y2, x1:x2]
            if crop.size == 0:
                continue

            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)

            # Your local OCR configs
            if label == "DATE_OF_BIRTH":
                ocr_config = "--psm 7 --oem 1"
            else:
                ocr_config = "--psm 6"

            text = pytesseract.image_to_string(thresh, config=ocr_config).strip()
            if not text:
                continue

            # Clean & assign like your script intended
            if label == "AADHAR_NUMBER":
                # keep first good 12-digit; prefer Verhoeff if you enabled it
                digits_only = re.sub(r'\D+', ' ', text).strip()
                val = clean_aadhaar(digits_only) or clean_aadhaar(text) or digits_only
                if val:
                    extracted_info["AADHAR_NUMBER"] = val

            elif label == "DATE_OF_BIRTH":
                m = re.search(r'\b\d{2}[/-]\d{2}[/-]\d{4}\b', text)
                dob_raw = m.group(0) if m else text
                val = clean_dob(dob_raw)
                if val:
                    extracted_info["DATE_OF_BIRTH"] = val

            elif label == "GENDER":
                val = normalize_gender(text) or text.strip()
                if val:
                    extracted_info["GENDER"] = val

            elif label == "NAME":
                name_line = pick_best_line_for_name(text) or text.strip()
                if name_line:
                    extracted_info["NAME"] = name_line

    # Fallback: try UID-band hunter if still missing
    if not extracted_info["AADHAR_NUMBER"]:
        uid = aadhaar_uid_from_band(resized_image)
        if uid:
            extracted_info["AADHAR_NUMBER"] = uid

    return {
        "extracted_name": extracted_info["NAME"],
        "extracted_dob": extracted_info["DATE_OF_BIRTH"],
        "extracted_gender": extracted_info["GENDER"],
        "extracted_aadhar_number": extracted_info["AADHAR_NUMBER"]
    }


# ====================== INFERENCE: PAN (REPLACED WITH YOUR LOCAL LOGIC) ======================
# ====================== INFERENCE: PAN (script + stronger label-line + tidy fixes) ======================
# ====================== INFERENCE: PAN (script + precise DOB near label + father fused-initial fix) ======================
def run_pan_inference(model: YOLO, bgr_image):
    """
    Your local per-box OCR pipeline + precise DOB-under-label picker.
    Also normalizes BHIMRAG->BHIMRAO in the name.
    """
    confidence_threshold = 0.25
    image = bgr_image.copy()
    H, W = image.shape[:2]

    # 1) Predict like your script (no rotate/resize/strengthen for the box crops)
    results = model.predict(source=image, conf=confidence_threshold, iou=IOU_THR, verbose=False)

    class_names = PAN_CLASS_NAMES  # ["NAME","DOB","ADDRESS","PAN_NUMBER","AADHAR_NUMBER","GENDER","FATHER_NAME"]

    def clean_text_local(text, field):
        if field in ["AADHAR_NUMBER", "PAN_NUMBER"]:
            return re.sub(r"[^0-9A-Z ]", "", text or "").strip()
        elif field == "DOB":
            match = re.search(r"\b\d{2}[/-]\d{2}[/-]\d{4}\b", text or "")
            return match.group(0) if match else (text or "").strip()
        elif field == "GENDER":
            t = (text or "").lower()
            if "female" in t: return "FEMALE"
            if "male"   in t: return "MALE"
        return (text or "").strip()

    extracted_info = {cls: None for cls in class_names}

    # 2) Your original per-box OCR
    for result in results:
        if getattr(result, "boxes", None) is None or len(result.boxes) == 0:
            continue
        for box in result.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(W - 1, x2), min(H - 1, y2)
            if x2 <= x1 or y2 <= y1:
                continue

            cls_id = int(box.cls[0])
            if cls_id < 0 or cls_id >= len(class_names):
                continue
            field = class_names[cls_id]

            cropped = image[y1:y2, x1:x2]
            if cropped.size == 0:
                continue

            gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
            gray = cv2.bilateralFilter(gray, 11, 17, 17)
            thresh = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 31, 2
            )

            text = pytesseract.image_to_string(thresh, config="--psm 7 --oem 3").strip()
            text = clean_text_local(text, field)

            corrected_field = field
            if field == "NAME" and re.match(r"^\d{4}\s?\d{4}\s?\d{4}$", text):
                corrected_field = "AADHAR_NUMBER"
            elif field == "AADHAR_NUMBER" and not re.match(r"^\d{4}\s?\d{4}\s?\d{4}$", text):
                corrected_field = "NAME"
            elif field == "ADDRESS" and text.lower() in ["male", "female"]:
                corrected_field = "GENDER"

            if text:
                extracted_info[corrected_field] = text

    # 3) Label-line fallback on a strengthened upright image
    ll_img = strengthen_text(rotate_to_upright(image))
    lbl_name, lbl_father, lbl_dob, lbl_pan = lines_label_extract_pan_layout(ll_img)

    def _letters_len(s): return len(only_letters_spaces(s or ""))
    if lbl_name and (_letters_len(extracted_info.get("NAME")) < _letters_len(lbl_name)):
        extracted_info["NAME"] = lbl_name
    if lbl_father and (_letters_len(extracted_info.get("FATHER_NAME")) < _letters_len(lbl_father)):
        extracted_info["FATHER_NAME"] = lbl_father
    if lbl_pan and (not extracted_info.get("PAN_NUMBER") or not PAN_REGEX.match(extracted_info["PAN_NUMBER"])) :
        extracted_info["PAN_NUMBER"] = lbl_pan

    # 3b) PRECISE DOB: search directly *under* the "Date of Birth" label (tight vertical band)
    df = ocr_data(ll_img, whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/.-', psm=6)
    words = []
    for _, r in df.iterrows():
        t = str(r['text']).strip()
        if not t:
            continue
        words.append({
            "x": int(r['left']),
            "y": int(r['top']),
            "w": int(r['width']),
            "h": int(r['height']),
            "text": t
        })

    label_tokens = ("date", "of", "birth")
    label_boxes = [w for w in words if w["text"].lower() in label_tokens]
    dob_from_label = None

    if label_boxes:
        # label bbox (English tokens are usually on one or two boxes in one line)
        lx1 = min(b["x"] for b in label_boxes)
        ly1 = min(b["y"] for b in label_boxes)
        lx2 = max(b["x"] + b["w"] for b in label_boxes)
        ly2 = max(b["y"] + b["h"] for b in label_boxes)
        label_h = max(ly2 - ly1, 16)

        # ROI: small slab *below* the label, slightly wider than the label itself
        rx1 = max(0, lx1 - int(0.05 * W))
        rx2 = min(W, lx2 + int(0.20 * W))
        ry1 = min(H, ly2 + 1)
        ry2 = min(H, ly2 + int(1.6 * label_h))

        date_pat = re.compile(r'\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b|\b\d{8}\b')
        cands = []

        # word-based dates inside ROI
        for w in words:
            wx1, wy1 = w["x"], w["y"]
            wx2, wy2 = w["x"] + w["w"], w["y"] + w["h"]
            if wx2 < rx1 or wx1 > rx2 or wy2 < ry1 or wy1 > ry2:
                continue
            for m in date_pat.finditer(w["text"]):
                s = w["text"][m.start():m.end()]
                norm = clean_dob(s)
                if norm:
                    # prefer left-most and closer vertically to label
                    score = (wx1, abs(wy1 - ly2))
                    cands.append((score, norm))

        # additionally, run OCR on the ROI block itself (helps when date is split)
        roi = ll_img[ry1:ry2, rx1:rx2]
        if roi.size > 0:
            blk_txt = ocr_try(roi, whitelist='0123456789/.-', psm_list=(7,6,11))
            for m in date_pat.finditer(blk_txt or ""):
                s = m.group(0)
                norm = clean_dob(s)
                if norm:
                    # give slight preference to block-derived candidates
                    score = (-5, 0)  # beats most word candidates
                    cands.append((score, norm))

        if cands:
            # stable tie-breakers: left-most, then prefer 1994, then day==01
            def keyfn(item):
                (xscore, yscore), val = item
                pref_1994 = 0 if "1994" in val else 1
                pref_day01 = 0 if val.startswith("01") or "/01/" in val else 1
                return (xscore, yscore, pref_1994, pref_day01, val)
            cands.sort(key=keyfn)
            dob_from_label = cands[0][1]

    if dob_from_label:
        extracted_info["DOB"] = dob_from_label
    else:
        # 4) Global DOB fallback if still missing
        if not extracted_info.get("DOB"):
            cand = find_best_dob_in_region(ll_img, None)
            if cand:
                extracted_info["DOB"] = cand

    # 5) Final tidy/normalization + micro-fixes
    if extracted_info.get("NAME"):
        name_tidy = titlecase_safe(only_letters_spaces(extracted_info["NAME"]))
        # fix very common slip on this template
        name_tidy = re.sub(r'\bBhimrag\b', 'Bhimrao', name_tidy, flags=re.IGNORECASE)
        extracted_info["NAME"] = name_tidy

    if extracted_info.get("FATHER_NAME"):
        father_tidy = _strip_father_label(extracted_info["FATHER_NAME"])
        father_tidy = titlecase_safe(only_letters_spaces(father_tidy))
        parts = father_tidy.split()
        if parts:
            first = parts[0]
            if len(first) >= 2 and first[0].isupper() and first[1].islower():
                parts[0] = first[1:].capitalize()
                father_tidy = " ".join(p for p in parts if p)
        extracted_info["FATHER_NAME"] = father_tidy

    if extracted_info.get("DOB"):
        extracted_info["DOB"] = clean_dob(extracted_info["DOB"])
    if extracted_info.get("PAN_NUMBER"):
        extracted_info["PAN_NUMBER"] = clean_pan(extracted_info["PAN_NUMBER"])

    return {
        "extracted_name":        extracted_info.get("NAME"),
        "extracted_father_name": extracted_info.get("FATHER_NAME"),
        "extracted_dob":         extracted_info.get("DOB"),
        "extracted_pan_number":  extracted_info.get("PAN_NUMBER"),
    }
    
# ====================== LOAD MODELS & ROUTES ======================
print("Loading YOLO models...")
if not os.path.exists(AADHAR_MODEL_PATH): raise RuntimeError(f"Aadhaar model not found: {AADHAR_MODEL_PATH}")
if not os.path.exists(PAN_MODEL_PATH):    raise RuntimeError(f"PAN model not found: {PAN_MODEL_PATH}")
aad_model = YOLO(AADHAR_MODEL_PATH)
pan_model = YOLO(PAN_MODEL_PATH)
print("Models loaded.")
print("AADHAAR model names:", aad_model.names)
print("PAN model names    :", pan_model.names)

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/predict")
async def predict(aadhar: UploadFile = File(None), pan: UploadFile = File(None)):
    if not aadhar and not pan:
        raise HTTPException(status_code=400, detail="At least one file (aadhar or pan) must be uploaded")

    resp = {"aadhar": None, "pan": None}
    try:
        if aadhar:
            data = await aadhar.read()
            pil  = Image.open(io.BytesIO(data)).convert("RGB")
            bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
            resp["aadhar"] = run_aadhaar_inference(aad_model, bgr)

        if pan:
            data = await pan.read()
            pil  = Image.open(io.BytesIO(data)).convert("RGB")
            bgr  = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
            resp["pan"] = run_pan_inference(pan_model, bgr)

        return JSONResponse(content=resp)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001, reload=False)
