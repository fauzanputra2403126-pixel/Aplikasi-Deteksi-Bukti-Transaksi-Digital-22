import numpy as np
from PIL import Image, ImageOps, ImageChops
import pytesseract, io, re

try:
    from modules.template_generator import PROVIDER_CONFIGS
except ModuleNotFoundError:
    from template_generator import PROVIDER_CONFIGS

def clean_nominal_string(raw_str):
    cleaned = ''.join(filter(str.isdigit, str(raw_str)))
    return cleaned if cleaned else "0"

def parse_nominal_from_ocr(full_text):
    """
    Ekstrak nominal dari teks OCR secara cerdas tanpa terikat crop terpotong.
    Mendukung SeaBank, Bank BCA, ShopeePay, dan format m-Banking lainnya.
    """
    lines = [line.strip() for line in full_text.split('\n') if line.strip()]
    
    # Priority 1: Check for keywords "NOMINAL", "JUMLAH TRANSFER", "JUMLAH TOTAL"
    for i, line in enumerate(lines):
        if re.search(r'NOMINAL|JUMLAH\s*TRANSFER|JUMLAH\s*TOTAL', line, re.IGNORECASE):
            search_block = " ".join(lines[i:min(i+3, len(lines))])
            matches = re.findall(r'[\d\.\,]{3,}', search_block)
            for m in matches:
                val = m.rstrip('.,')
                if val.endswith('.00') or val.endswith(',00'):
                    val = val[:-3]
                digits = clean_nominal_string(val)
                if len(digits) >= 4:
                    return digits

    # Priority 2: Look for Rp amounts (e.g. Rp 120.000, Rp 8.000, Rp 5.400.000.00)
    rp_candidates = []
    for line in lines:
        matches = re.findall(r'(?:Rp|RP|rp|Rp\.)\s*([\d\.\,]+)', line)
        for m in matches:
            val = m.rstrip('.,')
            if val.endswith('.00') or val.endswith(',00'):
                val = val[:-3]
            digits = clean_nominal_string(val)
            if digits and int(digits) > 0:
                rp_candidates.append(int(digits))
                
    if rp_candidates:
        filtered = [v for v in rp_candidates if v < 1_000_000_000]
        if filtered:
            return str(max(filtered))

    # Fallback: largest formatted monetary number
    all_num_matches = re.findall(r'\b\d{1,3}(?:[\.\,]\d{3})+(?:[\.\,]\d{2})?\b', full_text)
    nums = []
    for m in all_num_matches:
        val = m.rstrip('.,')
        if val.endswith('.00') or val.endswith(',00'):
            val = val[:-3]
        digits = clean_nominal_string(val)
        if digits:
            nums.append(int(digits))
    if nums:
        filtered = [v for v in nums if v < 1_000_000_000]
        if filtered:
            return str(max(filtered))

    return "0"

def extract_provider_nominal_ocr(img_input, provider_name="SeaBank"):
    """
    Ekstrak gambar dan lakukan pembacaan OCR Cerdas untuk mendapatkan nominal.
    """
    if isinstance(img_input, Image.Image):
        raw_img = img_input.convert('RGB')
    else:
        raw_img = Image.open(img_input).convert('RGB')
        
    gray = ImageOps.autocontrast(raw_img.convert('L'))
    
    try:
        full_ocr = pytesseract.image_to_string(gray)
    except Exception:
        try:
            full_ocr = pytesseract.image_to_string(raw_img)
        except Exception:
            full_ocr = ""
            
    digits_found = parse_nominal_from_ocr(full_ocr)
    
    date_matches = re.findall(r'\d{1,2}[\/\-\s]\d{1,2}[\/\-\s]\d{2,4}', full_ocr)
    extracted_date = date_matches if date_matches else ""
    
    ref_matches = re.findall(r'[A-Za-z0-9]{8,20}', full_ocr)
    extracted_ref = ref_matches if ref_matches else ""
    
    return raw_img, digits_found, extracted_date, extracted_ref, full_ocr

# Alias Kompatibilitas Lengkap (Mencegah ImportError)
extract_multi_fields_ocr = extract_provider_nominal_ocr
extract_nominal_ocr = extract_provider_nominal_ocr

def extract_roi_and_foreground(img_input, target_size=(280, 80)):
    """
    Ekstraksi ROI & Masker Piksel Teks (Foreground Only)
    """
    if isinstance(img_input, Image.Image):
        raw_img = img_input.convert('L')
    else:
        raw_img = Image.open(img_input).convert('L')
        
    contrast_img = ImageOps.autocontrast(raw_img)
    np_img = np.array(contrast_img)
    mean_val = np.mean(np_img)
    threshold = int(mean_val * 0.85)
    
    binary_np = np.where(np_img < threshold, 0, 255).astype(np.uint8)
    binary_pil = Image.fromarray(binary_np)
    
    inverted = ImageOps.invert(binary_pil)
    bbox = inverted.getbbox()
    
    if bbox:
        cropped_text = binary_pil.crop(bbox)
        w = bbox - bbox
        h = bbox - bbox
        aspect_ratio = w / float(max(h, 1))
    else:
        aspect_ratio = 1.0
        cropped_text = binary_pil
        
    canvas = Image.new('L', target_size, color=255)
    cw, ch = cropped_text.size
    tw, th = target_size
    
    scale = min((tw - 20) / max(cw, 1), (th - 20) / max(ch, 1), 1.0)
    new_w = max(int(cw * scale), 1)
    new_h = max(int(ch * scale), 1)
    
    resized_text = cropped_text.resize((new_w, new_h), Image.Resampling.LANCZOS)
    
    paste_x = (tw - new_w) // 2
    paste_y = (th - new_h) // 2
    canvas.paste(resized_text, (paste_x, paste_y))
    
    np_canvas = np.array(canvas)
    binary_matrix = np.where(np_canvas < 128, 1, 0).astype(np.uint8)
    binary_vector = binary_matrix.flatten()
    
    return canvas, binary_vector, aspect_ratio

extract_roi_and_binarize = extract_roi_and_foreground

def convert_template_to_vector(template_pil_image, target_size=(280, 80)):
    canvas, vec, aspect_ratio = extract_roi_and_foreground(template_pil_image, target_size=target_size)
    return vec, aspect_ratio

def compute_ela_score(img_input, quality=90):
    if isinstance(img_input, Image.Image):
        img = img_input.convert('RGB')
    else:
        img = Image.open(img_input).convert('RGB')
        
    buffer = io.BytesIO()
    img.save(buffer, 'JPEG', quality=quality)
    buffer.seek(0)
    resaved = Image.open(buffer)
    
    diff = ImageChops.difference(img, resaved)
    np_diff = np.array(diff)
    return float(np.mean(np_diff))