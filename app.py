import streamlit as st
import pandas as pd
import re

# Page setup
st.set_page_config(page_title="EstateHub", page_icon="🏘️", layout="centered")
st.title("🏘️ EstateHub")
st.caption("Your trusted neighborhood marketplace & local service directory.")

# Database & Form Links (split domains so copy-paste stays exact)
SHEET_ID = "1d_FyCKYXDVwNWFeAuHz3z83yuvV1uNDXCH8H4j1GoFo"
form_host = "forms" + ".gle"
PRODUCT_FORM_URL = f"https://{form_host}/MWPzAfKhqMTSd7RJA"
SERVICE_FORM_URL = f"https://{form_host}/TLDWupX6bUwqxTUK7"

@st.cache_data(ttl=30)
def load_data(tab_name):
    sheet_host = "docs.google" + ".com"
    url = f"https://{sheet_host}/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={tab_name}"
    df = pd.read_csv(url)
    df.columns = [c.strip() for c in df.columns]
    return df

# Extract Google Drive file IDs from comma-separated form upload links
def extract_drive_ids(cell_value):
    if not isinstance(cell_value, str):
        return []
    links = [link.strip() for link in cell_value.split(",") if link.strip()]
    file_ids = []
    for link in links:
        match = re.search(r'(?:id=|/d/)([a-zA-Z0-9_-]{25,})', link)
        if match:
            file_ids.append((match.group(1), link))
    return file_ids

def find_col(df, keywords):
    for col in df.columns:
        if any(k.lower() in col.lower() for k in keywords):
            return col
    return None

try:
    products_df = load_data("Products")
    services_df = load_data("Services")
except Exception as e:
    st.error("Could not connect to database. Ensure tabs are named 'Products' and 'Services' and sheet is shared.")
    st.stop()

p_estate = find_col(products_df, ["estate"])
s_estate = find_col(services_df, ["estate"])

# --- MULTI-ESTATE SELECTOR ---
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

# --- TAB 1: PRODUCTS ---
with tab1:
    st.header("Items for Sale")
    
    p_item = find_col(products_df, ["item"])
    p_price = find_col(products_df, ["price"])
    p_cat = find_col(products_df, ["category"])
    p_seller = find_col(products_df, ["seller"])
    p_phone = find_col(products_df, ["whatsapp", "phone", "number"])
    p_desc = find_col(products_df, ["description", "details"])
    p_media = find_col(products_df, ["photo", "video", "image", "file"])

    col_s, col_c = st.columns([2, 1])
    with col_s:
        search_prod = st.text_input("Search items (e.g., zobo, chin chin, phone):")
    with col_c:
        cats = ["All Categories"] + sorted(products_df[p_cat].dropna().unique().tolist()) if p_cat else ["All Categories"]
        selected_cat = st.selectbox("Category:", cats)

    if search_prod and not products_df.empty and p_item:
        products_df = products_df[products_df[p_item].astype(str).str.contains(search_prod, case=False, na=False)]
    if selected_cat != "All Categories" and p_cat:
        products_df = products_df[products_df[p_cat] == selected_cat]

    # Show newest listings first
    products_df = products_df.iloc[::-1]

    if products_df.empty:
        st.info("No products listed yet. Be the first to post in the '➕ Post Listing' tab!")
    else:
        wa_host = "wa" + ".me"
        gdrive_host = "drive.google" + ".com"
        for _, row in products_df.iterrows():
            with st.container(border=True):
                # Display uploaded photos and/or video link
                if p_media and pd.notna(row[p_media]):
                    media_items = extract_drive_ids(str(row[p_media]))
                    if media_items:
                        img_urls = [f"https://{gdrive_host}/thumbnail?id={fid}&sz=w1000" for fid, _ in media_items]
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

# --- TAB 2: SERVICES & SKILLS ---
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

    # Show newest listings first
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

# --- TAB 3: POST LISTING ---
with tab3:
    st.header("Sell an Item or Register Your Skill")
    st.write("Submit your listing using the forms below. New entries appear on EstateHub within 30 seconds!")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🛒 Sell a Product")
        st.write("Upload up to 5 photos/short videos, price, and description of what you are selling.")
        st.link_button("➕ Post a Product", PRODUCT_FORM_URL, use_container_width=True)
    with col2:
        st.subheader("🛠️ Offer a Skill/Service")
        st.write("List your gas delivery, repairs, catering, beauty, or home services.")
        st.link_button("➕ Register a Skill/Service", SERVICE_FORM_URL, use_container_width=True)
