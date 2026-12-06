import streamlit as st
import pandas as pd

# Page setup
st.set_page_config(page_title="EstateHub", page_icon="🏘️", layout="centered")
st.title("🏘️ EstateHub")
st.caption("Your trusted neighborhood marketplace & local service directory.")

# Your connected Google Sheet ID
SHEET_ID = "1d_FyCKYXDVwNWFeAuHz3z83yuvV1uNDXCH8H4j1GoFo"

@st.cache_data(ttl=60)
def load_data(tab_name):
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={tab_name}"
    return pd.read_csv(url)

# Load both tabs
try:
    products_df = load_data("Products")
    services_df = load_data("Services")
except Exception as e:
    st.error("Could not connect to the database. Make sure the sheet is shared as 'Anyone with the link' and tabs are named 'Products' and 'Services'.")
    st.stop()

# --- MULTI-ESTATE SELECTOR ---
estates_prod = products_df['Estate_Name'].dropna().unique().tolist() if 'Estate_Name' in products_df.columns else []
estates_serv = services_df['Estate_Name'].dropna().unique().tolist() if 'Estate_Name' in services_df.columns else []
all_estates = sorted(list(set(estates_prod + estates_serv)))

selected_estate = st.selectbox("📍 Select Your Estate:", ["All Estates"] + all_estates)

# Filter data by selected estate
if selected_estate != "All Estates":
    if 'Estate_Name' in products_df.columns:
        products_df = products_df[products_df['Estate_Name'] == selected_estate]
    if 'Estate_Name' in services_df.columns:
        services_df = services_df[services_df['Estate_Name'] == selected_estate]

# Navigation tabs
tab1, tab2, tab3 = st.tabs(["🛒 Buy Products", "🛠️ Find a Technician/Skill", "➕ Post Listing"])

# --- TAB 1: PRODUCTS ---
with tab1:
    st.header("Items for Sale")
    search_prod = st.text_input("Search items (e.g., food, clothes, electronics):")
    
    if search_prod and not products_df.empty:
        products_df = products_df[products_df['Item_Name'].astype(str).str.contains(search_prod, case=False, na=False)]
        
    if products_df.empty:
        st.info("No products listed in this estate yet.")
    else:
        for _, row in products_df.iterrows():
            with st.container(border=True):
                st.subheader(f"{row['Item_Name']} — ₦{row['Price']}")
                st.write(f"**Estate:** {row['Estate_Name']} | **Category:** {row['Category']} | **Seller:** {row['Seller_Name']}")
                st.write(str(row['Description']))
                phone = str(row['WhatsApp_Number']).replace("+", "").replace(".0", "").strip()
                st.link_button("💬 Chat with Seller on WhatsApp", f"https://wa.me{phone}")

# --- TAB 2: SERVICES & SKILLS ---
with tab2:
    st.header("Trusted Artisans & Technicians")
    search_serv = st.text_input("Search skills (e.g., Gas, Phone repair, Plumber):")
    
    if search_serv and not services_df.empty:
        services_df = services_df[services_df['Service_Type'].astype(str).str.contains(search_serv, case=False, na=False)]
        
    if services_df.empty:
        st.info("No services listed in this estate yet.")
    else:
        for _, row in services_df.iterrows():
            with st.container(border=True):
                st.subheader(f"🔧 {row['Service_Type']}")
                st.write(f"**Estate:** {row['Estate_Name']} | **Provider:** {row['Provider_Name']}")
                st.write(str(row['Details']))
                phone = str(row['WhatsApp_Number']).replace("+", "").replace(".0", "").strip()
                st.link_button("📞 Message on WhatsApp", f"https://wa.me/{phone}")

# --- TAB 3: POST LISTING ---
with tab3:
    st.header("Sell an Item or List Your Skill")
    st.write("Want neighbors to see your product or service on EstateHub?")
    st.info("Google Form submission link coming soon!")
