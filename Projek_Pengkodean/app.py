import streamlit as st
from PIL import Image
import numpy as np

try:
    from modules.template_generator import generate_reference_template, PROVIDER_CONFIGS
    from modules.converter import extract_provider_nominal_ocr, extract_roi_and_foreground, convert_template_to_vector, compute_ela_score
    from modules.hamming import compute_forensic_hamming
except ModuleNotFoundError:
    from template_generator import generate_reference_template, PROVIDER_CONFIGS
    from converter import extract_provider_nominal_ocr, extract_roi_and_foreground, convert_template_to_vector, compute_ela_score
    from hamming import compute_forensic_hamming

# 1. Konfigurasi Halaman Streamlit
st.set_page_config(
    page_title="VerifyID - Sistem Deteksi Transaksi Digital",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Custom CSS UI Gen-Z (Tampilan Cerah, Terang, Elegan, & High-Contrast)
st.markdown("""
<style>
    /* Background Utama Halaman Cerah & Clean */
    .stApp {
        background-color: #f8fafc;
        color: #0f172a;
        font-family: 'Inter', system-ui, sans-serif;
    }
    
    /* Panel Sidebar Terang & Rapi */
    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e2e8f0;
    }
    
    /* Card Container Elegan untuk Informasi & Visualisasi */
    .info-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.04);
        margin-bottom: 20px;
    }
    
    /* Banner Status ASLI (Hijau Segar & Cheerful) */
    .status-badge-asli {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: #ffffff;
        padding: 20px 28px;
        border-radius: 16px;
        font-weight: 800;
        font-size: 26px;
        text-align: center;
        box-shadow: 0 8px 25px rgba(16, 185, 129, 0.3);
        margin-bottom: 24px;
        letter-spacing: 0.5px;
    }
    
    /* Banner Status PALSU (Merah Tegas & Jelas) */
    .status-badge-palsu {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        color: #ffffff;
        padding: 20px 28px;
        border-radius: 16px;
        font-weight: 800;
        font-size: 26px;
        text-align: center;
        box-shadow: 0 8px 25px rgba(239, 68, 68, 0.3);
        margin-bottom: 24px;
        letter-spacing: 0.5px;
    }
    
    /* Kotak Penjelasan Teori Matematika */
    .math-explanation {
        background-color: #f0fdf4;
        border-left: 5px solid #10b981;
        padding: 16px 20px;
        border-radius: 8px;
        margin-top: 15px;
        color: #166534;
        font-size: 15px;
        line-height: 1.6;
    }

    .math-explanation-fail {
        background-color: #fef2f2;
        border-left: 5px solid #ef4444;
        padding: 16px 20px;
        border-radius: 8px;
        margin-top: 15px;
        color: #991b1b;
        font-size: 15px;
        line-height: 1.6;
    }

    /* Override teks streamlit agar tajam & terbaca jelas */
    h1, h2, h3, h4, h5, p, span, label {
        color: #0f172a !important;
    }
</style>
""", unsafe_allow_html=True)

# 3. Header Utama
st.title("🛡️ VerifyID: Sistem Deteksi Keaslian Transaksi Digital")
st.caption("Verifikasi Keaslian Resi m-Banking & e-Wallet Berbasis Teori Pengkodean Biner (Hamming Distance & Weight)")
st.markdown("---")

# 4. Sidebar Panel Parameter Transaksi (Bersih & Tanpa Slider Poin 3)
with st.sidebar:
    st.header("⚙️ Parameter Backend Tagihan")
    
    st.subheader("1. Provider Transfer")
    provider_choice = st.selectbox(
        "Pilih Bank / e-Wallet:",
        ["SeaBank", "Bank BCA", "ShopeePay"]
    )
    
    st.subheader("2. Nominal Tagihan Resmi Sistem")
    nominal_tagihan_input = st.text_input(
        "Nominal Tagihan Resmi (Rp):", 
        value="Rp 120.000",
        help="Nominal pembayaran resmi yang harus dibayar oleh pembeli dalam sistem."
    )
    
    st.markdown("---")
    st.success(f"**Provider Terpilih:** {provider_choice}\n\n**Metode Forensik:** ASCII Hamming Distance & Weight Engine")

# 5. Area Utama Input Gambar & Pratinjau
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📤 Unggah Bukti Transaksi")
    uploaded_file = st.file_uploader(
        f"Pilih berkas resi ({provider_choice}) - JPG/PNG", 
        type=['png', 'jpg', 'jpeg']
    )
    
    if uploaded_file:
        st.image(uploaded_file, caption=f"Gambar Bukti Uji ({provider_choice})", use_container_width=True)

with col_right:
    st.subheader("🔬 Pratinjau Analisis Biner")
    if uploaded_file:
        template_img = generate_reference_template(
            nominal_str=nominal_tagihan_input,
            provider_name=provider_choice
        )
        vec_x, ar_x = convert_template_to_vector(template_img)
        roi_img, vec_y, ar_y = extract_roi_and_foreground(uploaded_file)
        
        c1, c2 = st.columns(2)
        with c1:
            st.image(template_img, caption=f"Template Acuan System ({provider_choice})", use_container_width=True)
        with c2:
            st.image(roi_img, caption="ROI Terisolasi (y)", use_container_width=True)
            
        st.markdown("<br>", unsafe_allow_html=True)
        btn_analyze = st.button("🚀 Verifikasi Keaslian Resi", type="primary", use_container_width=True)

# 6. Hasil Verifikasi & Penjelasan Matematika Sederhana
if uploaded_file and 'btn_analyze' in locals() and btn_analyze:
    st.markdown("---")
    st.header("📋 Hasil Evaluasi Integritas Forensik")
    
    raw_img, digits_found, date_found, ref_found, raw_ocr = extract_provider_nominal_ocr(uploaded_file, provider_choice)
    ela_score = compute_ela_score(uploaded_file)
    
    results = compute_forensic_hamming(
        vec_x, vec_y, ar_x, ar_y, 
        nominal_tagihan=nominal_tagihan_input,
        nominal_resi_ocr=digits_found,
        ela_score=ela_score
    )
    
    if results['verdict'] == "VALID_ASLI":
        st.markdown(f'<div class="status-badge-asli">{results["title_output"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="status-badge-palsu">{results["title_output"]}</div>', unsafe_allow_html=True)
        
    st.markdown(f"**Ringkasan Analisis:** {results['description']}")
    
    st.markdown("### 📊 Dashboard Metrik Hamming Kode Biner")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Nominal Tagihan System (x)", f"Rp {int(results['str_nom_x']):,}")
    m2.metric("Nominal Resi Dibaca (y)", f"Rp {int(results['str_nom_y']) if results['str_nom_y'].isdigit() else results['str_nom_y']:,}")
    m3.metric("Jarak Hamming d(x,y)", f"{results['hd_nom']} bit beda")
    m4.metric("Bobot Hamming wt(e)", f"{results['hw_nom']} bit")
    
    st.markdown("### 💡 Penjelasan Matematika Kode Biner ($d(x,y)$ & $wt(e)$)")
    
    if results['verdict'] == "VALID_ASLI":
        st.markdown(f"""
        <div class="math-explanation">
            <b>🟢 Kenapa Resi Ini Dinyatakan ASLI?</b><br>
            1. <b>Vektor Biner Tagihan System (x):</b> Digit nominal tagihan <code>Rp {int(results['str_nom_x']):,}</code> dikonversi ke kode biner ASCII 8-bit.<br>
            2. <b>Vektor Biner Resi Uji (y):</b> Digit nominal yang terbaca pada foto resi <code>Rp {int(results['str_nom_y']):,}</code> dikonversi ke biner ASCII.<br>
            3. <b>Operasi XOR Error Vector (e = x ⊕ y):</b> Hasil pengurangan biner menunjukkan tidak ada perbedaan bit sama sekali.<br>
            4. <b>Jarak Hamming d(x,y) = 0 bit:</b> Berarti tagihan sistem dan resi <b>100% SAMA PERSIS</b>.<br>
            5. <b>Teorema Pengkodean Terbukti:</b> Nilai Jarak Hamming <code>d(x,y) = 0 bit</code> tepat sama dengan Bobot Hamming <code>wt(e) = 0 bit</code>.
        </div>
        """, unsafe_allow_html=True)
    else:
        val_y_display = f"Rp {int(results['str_nom_y']):,}" if results['str_nom_y'].isdigit() else results['str_nom_y']
        st.markdown(f"""
        <div class="math-explanation-fail">
            <b>🔴 Kenapa Resi Ini Dinyatakan PALSU?</b><br>
            1. <b>Vektor Biner Tagihan System (x):</b> Nominal tagihan yang diminta sistem adalah <code>Rp {int(results['str_nom_x']):,}</code>.<br>
            2. <b>Vektor Biner Resi Uji (y):</b> Namun, nominal yang terdeteksi pada foto resi adalah <code>{val_y_display}</code>.<br>
            3. <b>Operasi XOR Error Vector (e = x ⊕ y):</b> Terjadi ketidakcocokan bit biner antara tagihan dan resi.<br>
            4. <b>Jarak Hamming d(x,y) = {results['hd_nom']} bit beda:</b> Nilai <code>d(x,y) > 0</code> membuktikan secara matematis bahwa resi ini <b>PALSU / BEDA NOMINAL</b>.<br>
            5. <b>Teorema Pengkodean Terbukti:</b> Nilai Jarak Hamming <code>d(x,y) = {results['hd_nom']} bit</code> tepat sama dengan Bobot Hamming <code>wt(e) = {results['hw_nom']} bit</code>.
        </div>
        """, unsafe_allow_html=True)

elif not uploaded_file:
    st.info("👆 Silakan pilih provider di sidebar dan unggah berkas resi transaksi untuk memulai verifikasi.")