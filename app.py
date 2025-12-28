import streamlit as st
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.core.os_manager import ChromeType
from bs4 import BeautifulSoup
from collections import Counter
import time
from io import BytesIO

# --- CẤU HÌNH TRANG ---
st.set_page_config(page_title="SEO Content Master", layout="wide")

st.markdown("""
<style>
    .main {background-color: #f5f5f5;}
    h1 {color: #d93025;}
    .stButton>button {background-color: #d93025; color: white;}
</style>
""", unsafe_allow_html=True)

st.title("🚀 Phân Tích Outline & Xuất Excel (Pro)")
st.write("Tool chuyên dụng để quét Heading H1, H2, H3 của đối thủ (Bao gồm cả web chặn bot như An Cường).")

# --- HÀM CÀI ĐẶT DRIVER ---
@st.cache_resource
def get_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")

    service = Service(ChromeDriverManager(chrome_type=ChromeType.CHROMIUM).install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver

# --- GIAO DIỆN ---
urls_input = st.text_area("👉 Dán danh sách URL đối thủ (Mỗi dòng 1 link):", height=150)
col1, col2 = st.columns([1, 4])
with col1:
    start_btn = st.button("BẮT ĐẦU PHÂN TÍCH")

if start_btn and urls_input:
    url_list = [x.strip() for x in urls_input.split('\n') if x.strip()]

    progress_bar = st.progress(0)
    status_text = st.empty()

    all_data = []
    h2_corpus = []

    try:
        driver = get_driver()

        for i, url in enumerate(url_list):
            status_text.text(f"⏳ Đang xử lý ({i+1}/{len(url_list)}): {url}")
            try:
                driver.get(url)
                time.sleep(3)
                soup = BeautifulSoup(driver.page_source, 'html.parser')

                # Xóa rác
                for tag in soup(['script', 'style', 'header', 'footer', 'nav', 'aside', 'noscript']):
                    tag.decompose()

                headings = soup.find_all(['h1', 'h2', 'h3'])

                if headings:
                    for tag in headings:
                        text = tag.get_text(strip=True)
                        if text:
                            all_data.append({'URL': url, 'Thẻ': tag.name.upper(), 'Nội dung': text})
                            if tag.name == 'h2':
                                h2_corpus.append(text)
                else:
                    st.warning(f"⚠️ Không tìm thấy Heading ở: {url}")

            except Exception as e:
                st.error(f"❌ Lỗi link {url}: {e}")

            progress_bar.progress((i + 1) / len(url_list))

        status_text.text("✅ Đã xong!")
        progress_bar.empty()

        if all_data:
            st.divider()

            st.subheader("🔥 Gợi ý Outline (Các ý trùng lặp nhiều)")
            if h2_corpus:
                normalized_h2 = [h.lower().replace('là gì','').replace('như thế nào','').strip() for h in h2_corpus]
                common = Counter(normalized_h2).most_common(10)

                for topic, count in common:
                    if count > 1:
                        st.success(f"📌 **{topic.title()}** (Xuất hiện ở {count} bài viết)")
                    else:
                        st.info(f"🔹 {topic.title()}")
            else:
                st.write("Chưa đủ dữ liệu H2 để gợi ý.")

            st.divider()
            st.subheader("📄 Dữ liệu chi tiết")
            df = pd.DataFrame(all_data)
            st.dataframe(df, use_container_width=True)

            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False)
            excel_data = output.getvalue()

            st.download_button(
                label="📥 TẢI FILE EXCEL VỀ MÁY",
                data=excel_data,
                file_name="SEO_Outline_Analysis.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary"
            )

    except Exception as e:
        st.error(f"Lỗi khởi động Driver: {e}")
