import numpy as np

try:
    from modules.template_generator import string_to_ascii_binary_vector, clean_nominal_string
except ModuleNotFoundError:
    from template_generator import string_to_ascii_binary_vector, clean_nominal_string

def compute_ascii_hamming(str1, str2):
    """Menghitung Hamming Distance dan Weight Vektor Biner ASCII antara dua string."""
    s1 = str(str1).strip()
    s2 = str(str2).strip()
    max_len = max(len(s1), len(s2), 1)
    s1_pad = s1.ljust(max_len, ' ')
    s2_pad = s2.ljust(max_len, ' ')
    
    vec1 = string_to_ascii_binary_vector(s1_pad)
    vec2 = string_to_ascii_binary_vector(s2_pad)
    
    error_vector = np.bitwise_xor(vec1, vec2)
    hd = int(np.sum(error_vector))
    hw = int(np.count_nonzero(error_vector))
    sim = (1.0 - (hd / len(vec1))) * 100.0
    return hd, hw, len(vec1), sim

def compute_forensic_hamming(
    vector_x=None, vector_y=None, ar_x=1.0, ar_y=1.0, 
    nominal_tagihan="120000", nominal_resi_ocr="120000", 
    date_tagihan="", date_resi_ocr="",
    ref_tagihan="", ref_resi_ocr="",
    ela_score=0.0, ela_threshold=18.0
):
    """
    Mesin Forensik Hamming:
    1. Vektor Biner ASCII Nominal: Tagihan Sistem (x) vs Resi Uji (y)
    2. Vektor Error e = x XOR y
    3. Hamming Distance d(x,y) dan Hamming Weight wt(e)
    4. Evaluasi Teorema d(x,y) == wt(e)
    """
    str_nom_x = clean_nominal_string(nominal_tagihan)
    str_nom_y = clean_nominal_string(nominal_resi_ocr) if nominal_resi_ocr else "0"
    
    hd_nom, hw_nom, bits_nom, sim_nom = compute_ascii_hamming(str_nom_x, str_nom_y)
    
    date_x = str(date_tagihan).strip()
    date_y = str(date_resi_ocr).strip() if date_resi_ocr else date_x
    hd_date, hw_date, bits_date, sim_date = compute_ascii_hamming(date_x, date_y)
    
    ref_x = str(ref_tagihan).strip()
    ref_y = str(ref_resi_ocr).strip() if ref_resi_ocr else ref_x
    hd_ref, hw_ref, bits_ref, sim_ref = compute_ascii_hamming(ref_x, ref_y)
    
    total_hd_ascii = hd_nom + (hd_date if date_x else 0) + (hd_ref if ref_x else 0)
    total_hw_ascii = hw_nom + (hw_date if date_x else 0) + (hw_ref if ref_x else 0)
    
    if vector_x is not None and vector_y is not None and len(vector_x) == len(vector_y):
        fg_mask = (vector_x == 1) | (vector_y == 1)
        total_fg_pixels = int(np.sum(fg_mask))
        if total_fg_pixels > 0:
            err_fg = np.bitwise_xor(vector_x[fg_mask], vector_y[fg_mask])
            hd_fg = int(np.sum(err_fg))
            hw_fg = int(np.count_nonzero(err_fg))
            fg_sim_ratio = (1.0 - (hd_fg / total_fg_pixels)) * 100.0
        else:
            fg_sim_ratio, hd_fg, hw_fg = 100.0, 0, 0
    else:
        fg_sim_ratio, hd_fg, hw_fg = 100.0, 0, 0
        
    is_verified = (total_hd_ascii == total_hw_ascii) and (hd_fg == hw_fg)
    
    is_nominal_match = (str_nom_x == str_nom_y)
    is_date_match = (hd_date == 0) if date_x else True
    is_ref_match = (hd_ref == 0) if ref_x else True
    is_ela_clean = (ela_score <= ela_threshold)
    
    if is_nominal_match and is_date_match and is_ref_match and is_ela_clean:
        verdict = "VALID_ASLI"
        title_output = "🟢 BUKTI TRANSAKSI INI ASLI"
        description = (
            f"Dokumen terverifikasi 100% VALID & ASLI! Nominal tagihan sistem (Rp {int(str_nom_x):,}) "
            f"cocok sempurna dengan nominal resi (Rp {int(str_nom_y) if str_nom_y.isdigit() else str_nom_y:,}). "
            f"Jarak Hamming d(x,y) = 0 bit (0 bit beda) dan gambar bebas artefak editan digital."
        )
    else:
        verdict = "MANIPULASI_PALSU"
        title_output = "🔴 BUKTI TRANSAKSI INI PALSU"
        
        reasons = []
        if not is_nominal_match:
            val_y_str = f"Rp {int(str_nom_y):,}" if str_nom_y.isdigit() else str_nom_y
            reasons.append(
                f"Ketidakcocokan nominal biner ASCII (Tagihan Sistem: Rp {int(str_nom_x):,} vs Pembacaan Resi: {val_y_str}). "
                f"Terdapat perbedaan Jarak Hamming d(x,y) = {hd_nom} bit beda."
            )
        if date_x and not is_date_match:
            reasons.append(f"Ketidakcocokan tanggal transaksi (d_date = {hd_date} bit)")
        if ref_x and not is_ref_match:
            reasons.append(f"Ketidakcocokan No. Referensi (d_ref = {hd_ref} bit)")
        if not is_ela_clean:
            reasons.append(f"Terdeteksi artefak editan foto digital (Skor ELA = {ela_score:.2f} > {ela_threshold})")
            
        description = "TERINDIKASI MANIPULASI / PALSU! Alasan: " + " & ".join(reasons)

    return {
        'total_hd_ascii': total_hd_ascii,
        'total_hw_ascii': total_hw_ascii,
        'hd_nom': hd_nom,
        'hw_nom': hw_nom,
        'sim_nom': sim_nom,
        'hd_fg': hd_fg,
        'hw_fg': hw_fg,
        'fg_sim_ratio': fg_sim_ratio,
        'ela_score': ela_score,
        'is_verified': is_verified,
        'verdict': verdict,
        'title_output': title_output,
        'description': description,
        'str_nom_x': str_nom_x,
        'str_nom_y': str_nom_y
    }