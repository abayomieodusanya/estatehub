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
st.set_page_config(page_title="EstateHub", page_icon="🏘️", layout="centered")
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
        for _, row in products_df.iterrows():
            with st.container(border=True):
                if p_media and pd.notna(row[p_media]):
                    media_items = extract_drive_ids(str(row[p_media]))
                    if media_items:
                        img_urls = [fid if fid.startswith("http") else f"https://{gdrive_host}/thumbnail?id={fid}&sz=w1000" for fid, _ in media_items]

                        cols = st.columns(min(len(img_urls), 3))
                        for idx, img_url in enumerate(img_urls):
                            with cols[idx % 3]:
                                st.image(img_url, use_container_width=True)
                        with st.expander("🎬 View Full Photos / Video Links"):
                            for idx, (_, orig_link) in enumerate(media_items, 1):
                                st.markdown(f"[Open File {idx} on Google Drive]({orig_link})")
                item_title = row[p_item] if p_item and pd.notna(row[p_item]) else "Item"
                item_price = row[p_price] if p_price and pd.notna(row[p_price]) else ""
                st.subheader(f"{item_title} — ₦{item_price}")
                estate_val = row[p_estate] if p_estate and pd.notna(row[p_estate]) else "N/A"
                cat_val = row[p_cat] if p_cat and pd.notna(row[p_cat]) else "General"
                seller_val = row[p_seller] if p_seller and pd.notna(row[p_seller]) else "Neighbor"
                st.write(f"**Estate:** {estate_val} | **Category:** {cat_val} | **Seller:** {seller_val}")
                if p_desc and pd.notna(row[p_desc]):
                    st.write(str(row[p_desc]))
                if p_phone and pd.notna(row[p_phone]):
                    phone = str(row[p_phone]).replace("+", "").replace(".0", "").replace(" ", "").strip()
                    if phone.startswith("0") and len(phone) == 11:
                        phone = "234" + phone[1:]
                    st.link_button("💬 Chat with Seller on WhatsApp", f"https://{wa_host}/{phone}")
with tab2:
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
        st.warning("Bulk Uploader is currently offline (Admin: configure Service Account & DRIVE_FOLDER_ID in Secrets).")
    else:
        with st.container(border=True):
            st.subheader("1. Vendor Information")
            v_col1, v_col2, v_col3 = st.columns(3)
            with v_col1:
                v_estate = st.text_input("Estate Name / Street*", placeholder="e.g. Harmony Estate")
            with v_col2:
                v_seller = st.text_input("Your Name / Store Name*", placeholder="e.g. Tolu Fashion")
            with v_col3:
                v_phone = st.text_input("WhatsApp Number*", placeholder="e.g. 2348012345678")
            num_items = st.number_input("How many items do you want to upload right now?", min_value=1, max_value=30, value=3, step=1)
            st.subheader("2. Add Your Items & Individual Prices")
            items_to_submit = []
            for i in range(int(num_items)):
                with st.expander(f"Item #{i + 1}", expanded=(i < 3)):
                    c1, c2, c3 = st.columns([2, 1.5, 1])
                    with c1:
                        i_name = st.text_input("Item Name*", key=f"name_{i}", placeholder="e.g. Nike Air Sneakers")
                    with c2:
                        i_cat = st.selectbox("Category*", CATEGORIES, index=4, key=f"cat_{i}")
                    with c3:
                        i_price = st.text_input("Price (₦)*", key=f"price_{i}", placeholder="e.g. 25000")
                    i_desc = st.text_input("Description / Sizes / Colors", key=f"desc_{i}", placeholder="e.g. Sizes 40-44 available")
                    i_photos = st.file_uploader("Upload Photo(s) or Short Video", type=["png", "jpg", "jpeg", "webp", "mp4", "mov"], accept_multiple_files=True, key=f"photo_{i}")
                    items_to_submit.append((i_name, i_cat, i_price, i_desc, i_photos))
            if st.button("🚀 Publish All Items Now", type="primary", use_container_width=True):
                if not v_estate.strip() or not v_seller.strip() or not v_phone.strip():
                    st.error("Please fill in your Estate Name, Seller Name, and WhatsApp Number at the top.")
                else:
                    valid_items = [it for it in items_to_submit if it[0].strip() and it[2].strip()]
                    if not valid_items:
                        st.error("Please enter at least one item's Name and Price.")
                    else:
                        progress = st.progress(0, text="Uploading your catalog...")
                        sheet = gc.open_by_key(SHEET_ID).worksheet("Products")
                        headers = sheet.row_values(1)
                        for idx, (i_name, i_cat, i_price, i_desc, i_photos) in enumerate(valid_items):
                            uploaded_links = []
                            for f in i_photos:
                                link = upload_file_to_drive(drive_service, f, folder_id)
                                uploaded_links.append(link)
                            media_str = ", ".join(uploaded_links)
                            new_row = []
                            for h in headers:
                                hl = h.lower()
                                if "timestamp" in hl:
                                    new_row.append(datetime.now().strftime("%m/%d/%Y %H:%M:%S"))
                                elif "estate" in hl:
                                    new_row.append(v_estate.strip())
                                elif "photo" in hl or "video" in hl or "image" in hl or "file" in hl:
                                    new_row.append(media_str)
                                elif "item" in hl:
                                    new_row.append(i_name.strip())
                                elif "category" in hl:
                                    new_row.append(i_cat)
                                elif "price" in hl:
                                    new_row.append(i_price.strip())
                                elif "seller" in hl:
                                    new_row.append(v_seller.strip())
                                elif "whatsapp" in hl or "phone" in hl or "number" in hl:
                                    new_row.append(v_phone.strip())
                                elif "desc" in hl or "detail" in hl:
                                    new_row.append(i_desc.strip())
                                else:
                                    new_row.append("")
                            sheet.append_row(new_row, value_input_option="USER_ENTERED")
                            progress.progress((idx + 1) / len(valid_items), text=f"Published {idx + 1} of {len(valid_items)} items...")
                        st.cache_data.clear()
                        st.success(f"🎉 {len(valid_items)} item(s) published live to EstateHub! Switch to '🛒 Buy Products' to view them.")
