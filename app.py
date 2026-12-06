import streamlit as st
import pandas as pd
import re
import io
import requests
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
st.set_page_config(page_title="EstateHub", page_icon="🏘️", layout="wide")
st.title("🏘️ EstateHub")
st.caption("Your trusted neighborhood marketplace & local service directory.")
SHEET_ID = "1d_FyCKYXDVwNWFeAuHz3z83yuvV1uNDXCH8H4j1GoFo"
form_host = "forms" + ".gle"
PRODUCT_FORM_URL = f"https://{form_host}/MWPzAfKhqMTSd7RJA"
SERVICE_FORM_URL = f"https://{form_host}/TLDWupX6bUwqxTUK7"
CATEGORIES = ["Food", "Drinks & Beverages", "Confectionaries & Snacks", "Beauty & Cosmetics", "Fashion & Shoes", "Gadgets & Electronics", "Home & Kitchen", "Baby & Kids", "Health & Wellness", "Other"]
@st.cache_resource
def get_google_clients():
    if "gcp_service_account" not in st.secrets:
        return None, None
    gapi = "googleapis" + ".com"
    scopes = [f"https://www.{gapi}/auth/spreadsheets", f"https://www.{gapi}/auth/drive"]
    creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes)
    gc = gspread.authorize(creds)
    drive_service = build("drive", "v3", credentials=creds)
    return gc, drive_service
def upload_file_to_drive(drive_service, uploaded_file, folder_id):
    cloud_name = st.secrets.get("CLOUDINARY_CLOUD_NAME", "dp6tvvoa")
    preset = st.secrets.get("CLOUDINARY_UPLOAD_PRESET", "estatehub_preset")
    chost = "api.cloudinary" + ".com"
    url = f"https://{chost}/v1_1/{cloud_name}/auto/upload"
    res = requests.post(url, files={"file": (uploaded_file.name, uploaded_file.getvalue())}, data={"upload_preset": preset})
    res.raise_for_status()
    return res.json()["secure_url"]
@st.cache_data(ttl=20)
def load_data(tab_name):
    gc, _ = get_google_clients()
    if gc:
      ws=gc.open_by_key(SHEET_ID).worksheet(tab_name)
      rows = ws.get_all_values()
      if not rows:
        return pd.DataFrame()
      headers = [c.strip() for c in rows[0]]
      return pd.DataFrame(rows[1:], columns=headers)
    sheet_host = "docs.google" + ".com"
    url = f"https://{sheet_host}/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={tab_name}"
    df = pd.read_csv(url)
    df.columns = [c.strip() for c in df.columns]
    return df
def extract_drive_ids(cell_value):
    if not isinstance(cell_value, str):
        return []
    links = [link.strip() for link in cell_value.split(",") if link.strip()]
    file_ids = []
    for link in links:
        match = re.search(r"(?:id=|/d/)([a-zA-Z0-9_-]{25,})", link)
        if match:
            file_ids.append((match.group(1), link))
        elif link.startswith("http"):
            file_ids.append((link, link))
    return file_ids

def find_col(df, keywords):
    for col in df.columns:
        if any(k.lower() in col.lower() for k in keywords):
            return col
    return None
try:
    products_df = load_data("Products")
    services_df = load_data("Services")
except Exception:
    st.error("Could not connect to database. Ensure tabs are named 'Products' and 'Services'.")
    st.stop()
p_estate = find_col(products_df, ["estate"])
s_estate = find_col(services_df, ["estate"])
estates_prod = products_df[p_estate].dropna().astype(str).str.strip().unique().tolist() if p_estate else []
estates_serv = services_df[s_estate].dropna().astype(str).str.strip().unique().tolist() if s_estate else []
all_estates = sorted(list(set([e for e in (estates_prod + estates_serv) if e])))
selected_estate = st.selectbox("📍 Select Your Estate / Street:", ["All Estates"] + all_estates)
if selected_estate != "All Estates":
    if p_estate:
        products_df = products_df[products_df[p_estate].astype(str).str.strip() == selected_estate]
    if s_estate:
        services_df = services_df[services_df[s_estate].astype(str).str.strip() == selected_estate]
tab1, tab2, tab3 = st.tabs(["🛒 Buy Products", "🛠️ Find a Technician/Skill", "➕ Post Listing"])
with tab1:
    st.header("Items for Sale")
    p_item = find_col(products_df, ["item"])
    p_price = find_col(products_df, ["price"])
    p_cat = find_col(products_df, ["category"])
    p_seller = find_col(products_df, ["seller"])
    p_phone = find_col(products_df, ["whatsapp", "phone", "number"])
    p_desc = find_col(products_df, ["description", "details"])
    p_media = find_col(products_df, ["photo", "video", "image", "file"])
    col_s, col_c, col_v = st.columns([2, 1.3, 1.3])
    with col_s:
        search_prod = st.text_input("Search items:")
    with col_c:
        cats = ["All Categories"] + sorted(products_df[p_cat].dropna().unique().tolist()) if p_cat else ["All Categories"]
        selected_cat = st.selectbox("Category:", cats)
    with col_v:
        sellers = ["All Sellers"] + sorted(products_df[p_seller].dropna().unique().tolist()) if p_seller else ["All Sellers"]
        selected_seller = st.selectbox("Seller:", sellers)
    if search_prod and not products_df.empty and p_item:
        products_df = products_df[products_df[p_item].astype(str).str.contains(search_prod, case=False, na=False)]
    if selected_cat != "All Categories" and p_cat:
        products_df = products_df[products_df[p_cat] == selected_cat]
    if selected_seller != "All Sellers" and p_seller:
        products_df = products_df[products_df[p_seller] == selected_seller]
    products_df = products_df.iloc[::-1]
    if products_df.empty:
        st.info("No products listed yet. Post items in the '➕ Post Listing' tab!")
    else:
        wa_host = "wa" + ".me"
        gdrive_host = "drive.google" + ".com"
        rows_list = list(products_df.iterrows())
        for start_idx in range(0, len(rows_list), 4):
            grid_cols = st.columns(4)
            for col_idx, (_, row) in enumerate(rows_list[start_idx:start_idx + 4]):
                with grid_cols[col_idx]:
                    with st.container(border=True):
                        if p_media and pd.notna(row[p_media]) and str(row[p_media]).strip():
                            media_items = extract_drive_ids(str(row[p_media]))
                            if media_items:
                                img_urls = [fid if fid.startswith("http") else f"https://{gdrive_host}/thumbnail?id={fid}&sz=w1000" for fid, _ in media_items]
                                first_media = img_urls[0]
                                if any(first_media.lower().endswith(ext) for ext in [".mp4", ".mov", ".webm"]):
                                    st.video(first_media)
                                else:
                                    st.image(first_media, use_container_width=True)
                                if len(media_items) > 1 or any(u.lower().endswith((".mp4", ".mov", ".webm")) for u in img_urls):
                                    with st.expander(f"📸 All Media ({len(media_items)})"):
                                        for m_idx, (disp_u, orig_link) in enumerate(media_items, 1):
                                            if disp_u != first_media and not any(disp_u.lower().endswith(ext) for ext in [".mp4", ".mov", ".webm"]):
                                                st.image(disp_u, use_container_width=True)
                                            st.markdown(f"[Open File {m_idx}]({orig_link})")
                        item_title = row[p_item] if p_item and pd.notna(row[p_item]) else "Item"
                        item_price = row[p_price] if p_price and pd.notna(row[p_price]) else ""
                        st.markdown(f"#### {item_title}")
                        st.markdown(f"**₦{item_price}**")
                        estate_val = row[p_estate] if p_estate and pd.notna(row[p_estate]) else "N/A"
                        cat_val = row[p_cat] if p_cat and pd.notna(row[p_cat]) else "General"
                        seller_val = row[p_seller] if p_seller and pd.notna(row[p_seller]) else "Neighbor"
                        st.caption(f"📍 {estate_val} • 🏷️ {cat_val} • 👤 {seller_val}")
                        if p_desc and pd.notna(row[p_desc]) and str(row[p_desc]).strip():
                            st.write(str(row[p_desc]))
                        if p_phone and pd.notna(row[p_phone]) and str(row[p_phone]).strip():
                            phone = str(row[p_phone]).replace("+", "").replace(".0", "").replace(" ", "").strip()
                            if phone.startswith("0") and len(phone) == 11:
                                phone = "234" + phone[1:]
                            st.link_button("💬 Chat on WhatsApp", f"https://{wa_host}/{phone}", use_container_width=True)

    st.header("Trusted Artisans & Technicians")
    s_type = find_col(services_df, ["service", "category", "skill"])
    s_prov = find_col(services_df, ["provider", "name"])
    s_phone = find_col(services_df, ["whatsapp", "phone", "number"])
    s_det = find_col(services_df, ["details", "availability", "description"])
    search_serv = st.text_input("Search skills (e.g., Gas, Generator, Makeup, Plumber):")
    if search_serv and not services_df.empty and s_type:
        mask = services_df[s_type].astype(str).str.contains(search_serv, case=False, na=False)
        if s_det:
            mask = mask | services_df[s_det].astype(str).str.contains(search_serv, case=False, na=False)
        services_df = services_df[mask]
    services_df = services_df.iloc[::-1]
    if services_df.empty:
        st.info("No services listed yet. Register a skill in the '➕ Post Listing' tab!")
    else:
        wa_host = "wa" + ".me"
        for _, row in services_df.iterrows():
            with st.container(border=True):
                serv_title = row[s_type] if s_type and pd.notna(row[s_type]) else "Service"
                st.subheader(f"🔧 {serv_title}")
                estate_val = row[s_estate] if s_estate and pd.notna(row[s_estate]) else "N/A"
                prov_val = row[s_prov] if s_prov and pd.notna(row[s_prov]) else "Provider"
                st.write(f"**Estate:** {estate_val} | **Provider:** {prov_val}")
                if s_det and pd.notna(row[s_det]):
                    st.write(str(row[s_det]))
                if s_phone and pd.notna(row[s_phone]):
                    phone = str(row[s_phone]).replace("+", "").replace(".0", "").replace(" ", "").strip()
                    if phone.startswith("0") and len(phone) == 11:
                        phone = "234" + phone[1:]
                    st.link_button("📞 Message on WhatsApp", f"https://{wa_host}/{phone}")
with tab3:
    st.header("Post a Single Item or Register a Skill")
    col1, col2 = st.columns(2)
    with col1:
        st.link_button("➕ Single Product (Google Form)", PRODUCT_FORM_URL, use_container_width=True)
    with col2:
        st.link_button("🛠️ Register a Skill/Service", SERVICE_FORM_URL, use_container_width=True)
    st.divider()
    st.header("📦 Bulk Vendor Uploader (Multiple Shoes, Clothes & Items)")
    st.caption("Selling 5, 10, or 30 items with different prices? Enter your info once and upload all your items together!")
    gc, drive_service = get_google_clients()
    folder_id = st.secrets.get("DRIVE_FOLDER_ID", "")
    if not gc or not drive_service or not folder_id:
