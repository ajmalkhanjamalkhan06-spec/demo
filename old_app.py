import streamlit as st
import pandas as pd
from datetime import datetime
import database as db

# --- SETTINGS & CUSTOM CSS ---
db.init_db()
st.set_page_config(page_title="SmartScholar India", page_icon="🎓", layout="wide")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_email = ""
if "current_view" not in st.session_state:
    st.session_state.current_view = "Dashboard"

def local_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
    
    /* Main Background & Text Color */
    .stApp, .stApp > header {
        background-color: #f3f4f6;
        font-family: 'Inter', sans-serif;
        color: #1f2937;
    }
    
    /* Hero Banner */
    .hero-container {
        padding: 4rem 2rem;
        background: linear-gradient(135deg, #f59e0b, #ea580c);
        border-radius: 16px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 10px 25px rgba(234, 88, 12, 0.2);
    }
    .hero-container h1 {
        color: white;
        font-weight: 800;
        font-size: 3.5rem;
        margin-bottom: 0.5rem;
        letter-spacing: -0.025em;
    }
    .hero-container p {
        font-size: 1.25rem;
        opacity: 0.9;
        max-width: 700px;
        margin: 0 auto;
    }

    /* Scholarship Cards */
    .scholarship-card {
        background: white;
        padding: 2rem;
        border-radius: 16px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
        margin-bottom: 1.5rem;
        border-left: 6px solid #f97316;
        transition: all 0.3s ease;
    }
    .scholarship-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
    }
    .card-title {
        font-size: 1.5rem;
        font-weight: 800;
        color: #1f2937;
        margin-bottom: 1rem;
    }
    .card-meta {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1rem;
        margin-bottom: 1.5rem;
        color: #4b5563;
        font-size: 0.95rem;
    }
    .meta-item {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .badge-success { background: #10B981; color: white; padding: 6px 12px; border-radius: 999px; font-weight: 600; font-size: 0.85rem; }
    .badge-warning { background: #F59E0B; color: white; padding: 6px 12px; border-radius: 999px; font-weight: 600; font-size: 0.85rem; }
    .badge-neutral { background: #6B7280; color: white; padding: 6px 12px; border-radius: 999px; font-weight: 600; font-size: 0.85rem; }
    
    .card-prob { background: #ffedd5; color: #c2410c; padding: 6px 12px; border-radius: 999px; font-weight: 600; font-size: 0.85rem; }
    .urgent-deadline { color: #EF4444; font-weight: 600; }
    
    .apply-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 10px 24px;
        background: #ea580c;
        color: white !important;
        text-decoration: none;
        border-radius: 8px;
        font-weight: 600;
        transition: background 0.2s;
        width: max-content;
    }
    .apply-btn:hover {
        background: #c2410c;
    }
    </style>
    """, unsafe_allow_html=True)

# --- LOAD DATA ---
@st.cache_data
def load_data():
    try:
        df = pd.read_csv("scholarships.csv")
        df['Deadline_DT'] = pd.to_datetime(df['Deadline'])
        return df
    except Exception as e:
        return pd.DataFrame()

# --- RECOMMENDATION LOGIC ---
def calculate_score(row, user_income, user_course, user_state, user_cgpa, user_category, user_gender):
    score = 0
    # 1. Income match (Max 25): Limit should be greater than user income
    if row['Income_Limit'] >= user_income:
        score += 25
        
    # 2. Course match (Max 25)
    if row['Course'] == user_course:
        score += 25
    elif row['Course'] == 'All':
        score += 15
        
    # 3. CGPA match (Max 20)
    if user_cgpa >= row['Min_CGPA']:
        score += 20
        
    # 4. State match (Max 10)
    if row['State'] == user_state:
        score += 10
    elif row['State'] == 'All':
        score += 5
        
    # 5. Category Match (Max 10)
    if row['Category'] == user_category:
        score += 10
    elif row['Category'] == 'All':
        score += 8
        
    # 6. Gender Match (Max 10)
    if row['Gender'] == user_gender:
        score += 10
    elif row['Gender'] == 'Any':
        score += 8
        
    return score

# --- SUCCESS PREDICTOR LOGIC ---
def predict_success(row, user_income, user_course, user_cgpa):
    prob = 35 # Base probability
    
    # Needs minimum CGPA to even have a good chance
    if user_cgpa < row['Min_CGPA']:
        return 5
        
    if row['Course'] == user_course:
        prob += 20
    elif row['Course'] == 'All':
        prob += 10
        
    # Exceeding CGPA requirement drastically helps
    cgpa_diff = user_cgpa - row['Min_CGPA']
    if cgpa_diff > 1.0:
        prob += 20
    elif cgpa_diff > 0.5:
        prob += 10
        
    # Income logic
    if user_income <= row['Income_Limit']:
        ratio = user_income / max(row['Income_Limit'], 1)
        if ratio <= 0.3:
            prob += 20
        elif ratio <= 0.6:
            prob += 10
            
    return min(prob, 98)

# --- RULE-BASED AI LOGIC ---
def get_ai_response(prompt, df):
    prompt_lower = prompt.lower()
    
    target_course = []
    if "cybersecurity" in prompt_lower or "computer" in prompt_lower: target_course.append("Computer Science")
    if "engineering" in prompt_lower: target_course.append("Engineering")
    if "arts" in prompt_lower: target_course.append("Arts")
    if "medical" in prompt_lower or "doctor" in prompt_lower: target_course.append("Medical")
    
    target_gender = "Female" if "girls" in prompt_lower or "women" in prompt_lower else None
    
    target_cat = []
    if "sc" in prompt_lower or "st" in prompt_lower: 
        target_cat.append("SC")
        target_cat.append("ST")
    if "obc" in prompt_lower: target_cat.append("OBC")
    if "minority" in prompt_lower: target_cat.append("Minority")

    filtered_df = df.copy()
    any_filter_applied = False
    
    if target_course:
        filtered_df = filtered_df[filtered_df['Course'].isin(target_course + ['All'])]
        any_filter_applied = True
    if target_gender:
        filtered_df = filtered_df[filtered_df['Gender'].isin([target_gender, 'Any'])]
        any_filter_applied = True
    if target_cat:
        filtered_df = filtered_df[filtered_df['Category'].isin(target_cat + ['All'])]
        any_filter_applied = True
        
    if not any_filter_applied:
        return "I can help you find scholarships based on your profile or interests. Try asking 'What are some scholarships for engineering?' or 'Find scholarships for girls'."

    response = "Here are some of the best scholarships matching your query:\n\n"
    for _, row in filtered_df.head(5).iterrows():
        response += f"• **{row['Name']}** – Up to ₹{row['Amount']:,}/year\n"
    
    if filtered_df.empty:
        response = "I couldn't find any specific scholarships matching that exact query right now. Adjust your profile on the left or try another search!"

    return response

# --- VIEWS ---
def dashboard_view(df):
    
    # Hero Section
    st.markdown("""
    <div class="hero-container">
        <h1>🎓 SmartScholar India</h1>
        <p>Discover, match, and apply for the best Indian government and private scholarships with the power of AI.</p>
    </div>
    """, unsafe_allow_html=True)


    # Moving df empty check inside the dashboard to decouple data check from main routing

    # --- SIDEBAR FILTERS ---
    st.sidebar.header("🔍 Profile & Search Filters")
    st.sidebar.markdown("Help us recommend the best matches for you!")
    
    courses = ['Engineering', 'Medical', 'Arts', 'Science', 'Commerce', 'Law', 'Computer Science', 'Business']
    states = [
        'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 
        'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka', 
        'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 
        'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 
        'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal'
    ]
    categories = ['General', 'OBC', 'SC', 'ST', 'Minority']
    genders = ['Male', 'Female']
    user_course = st.sidebar.selectbox("Your Course", courses, index=courses.index(u_data['course']) if st.session_state.logged_in and u_data and u_data.get('course') in courses else 0)
    user_state = st.sidebar.selectbox("Your State", states, index=states.index(u_data['state']) if st.session_state.logged_in and u_data and u_data.get('state') in states else 0)
    user_category = st.sidebar.selectbox("Category", categories, index=categories.index(u_data['category']) if st.session_state.logged_in and u_data and u_data.get('category') in categories else 0)
    user_gender = st.sidebar.selectbox("Gender", genders, index=genders.index(u_data['gender']) if st.session_state.logged_in and u_data and u_data.get('gender') in genders else 0)
    user_income = st.sidebar.number_input("Family Annual Income (₹)", min_value=0.0, value=float(u_data['income']) if st.session_state.logged_in and u_data and u_data.get('income') else 250000.0, step=25000.0)
    user_cgpa = st.sidebar.slider("Current CGPA (0-10)", min_value=0.0, max_value=10.0, value=float(u_data['cgpa']) if st.session_state.logged_in and u_data and u_data.get('cgpa') else 7.5, step=0.1)

    # Calculate scores for all rows
    df['Match_Score'] = df.apply(lambda row: calculate_score(row, user_income, user_course, user_state, user_cgpa, user_category, user_gender), axis=1)
    df['Success_Prob'] = df.apply(lambda row: predict_success(row, user_income, user_course, user_cgpa), axis=1)

    # Sort primarily by score
    df = df.sort_values(by="Match_Score", ascending=False)
    
    # Apply Strict Filters or Show All Checkbox
    st.sidebar.markdown("---")
    show_only_eligible = st.sidebar.checkbox("Show Only Strictly Eligible Scholarships", value=False, help="Hide scholarships where you don't meet income, category, gender, or CGPA limits.")
    
    if show_only_eligible:
        df = df[
            (df['Income_Limit'] >= user_income) & 
            (df['Min_CGPA'] <= user_cgpa) &
            (df['Category'].isin(['All', user_category])) &
            (df['Gender'].isin(['Any', user_gender]))
        ]

    # --- DASHBOARD METRICS ---
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="📚 Matching Scholarships", value=len(df))
    with col2:
        top_matches = len(df[df['Match_Score'] >= 80])
        st.metric(label="🎯 Perfect Matches (>80%)", value=top_matches)
    with col3:
        avg_amount = f"₹{df['Amount'].mean():,.0f}" if len(df) > 0 else "₹0"
        st.metric(label="💰 Average Award Value", value=avg_amount)
    st.markdown("<br>", unsafe_allow_html=True)

    # --- TABS ---
    tab1, tab2, tab3, tab4 = st.tabs(["🏆 Recommended Scholarships", "📊 Analytics Dashboard", "✅ Eligibility Checker", "🤖 AI Assistant"])
    
    with tab1:
        st.subheader("Your Ranked Scholarship Matches")
        st.markdown(f"Displaying {len(df)} scholarships sorted from best match to lowest match based on your profile.")
        
        if len(df) == 0:
            st.info("No scholarships match your strict criteria. Try unchecking 'Show Only Strictly Eligible Scholarships' in the sidebar.")
            
        today = datetime.today()
        
        for index, row in df.head(50).iterrows(): # Show top 50 to prevent huge dom
            days_left = (row['Deadline_DT'] - today).days
            
            # Deadline logic
            deadline_icon = "📅"
            deadline_html = f"<span style='color: #4b5563;'>{deadline_icon} Deadline: {row['Deadline']}</span>"
            if 0 <= days_left <= 30:
                deadline_html = f"<span class='urgent-deadline'>🚨 Ending soon! ({days_left} days left)</span>"
            elif days_left < 0:
                deadline_html = f"<span style='color: #EF4444;'>❌ Expired ({abs(days_left)} days ago)</span>"
            
            # Match badge logic
            if row['Match_Score'] >= 80:
                badge_class = 'badge-success'
            elif row['Match_Score'] >= 50:
                badge_class = 'badge-warning'
            else:
                badge_class = 'badge-neutral'
                
            st.markdown(f"""
            <div class="scholarship-card">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 1rem;">
                    <div class="card-title">{row['Name']}</div>
                    <div style="display: flex; gap: 8px;">
                        <div class="{badge_class}">
                            🎯 {row['Match_Score']}% Match
                        </div>
                        <div class="card-prob">
                            🔮 {row['Success_Prob']}% Prob
                        </div>
                    </div>
                </div>
                <div class="card-meta">
                    <div class="meta-item"><span>📚</span> <strong>{row['Course']}</strong></div>
                    <div class="meta-item"><span>📍</span> <strong>{row['State']}</strong></div>
                    <div class="meta-item"><span>👥</span> <strong>{row['Category']} | {row['Gender']}</strong></div>
                    <div class="meta-item"><span>💰</span> <strong>Max Income:</strong> ₹{row['Income_Limit']:,}</div>
                    <div class="meta-item"><span>🎓</span> <strong>Min CGPA:</strong> {row['Min_CGPA']}</div>
                    <div class="meta-item"><span>💵</span> <strong>Award:</strong> ₹{row['Amount']:,}</div>
                    <div class="meta-item">{deadline_html}</div>
                </div>
                <a href="{row['Apply_Link']}" target="_blank" class="apply-btn">Apply Official Form 🚀</a>
            </div>
            """, unsafe_allow_html=True)
            
    with tab2:
        st.subheader("📊 Scholarship Analytics Dashboard")
        st.markdown("Visualizing the thousands of Indian government and private scholarships active right now.")
        
        if not df.empty:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Scholarships by Required CGPA**")
                cgpa_counts = df['Min_CGPA'].value_counts().sort_index()
                st.bar_chart(cgpa_counts)
                
            with c2:
                st.markdown("**Scholarships by Target Category**")
                cat_counts = df['Category'].value_counts()
                st.bar_chart(cat_counts)
                
            c3, c4 = st.columns(2)
            with c3:
                st.markdown("**Scholarships by Course Requirements**")
                course_counts = df['Course'].value_counts()
                st.bar_chart(course_counts)
                
            with c4:
                st.markdown("**Scholarships by Gender Targeting**")
                gender_counts = df['Gender'].value_counts()
                st.bar_chart(gender_counts)
                
    with tab3:
        st.subheader("Quick Eligibility Checker")
        st.markdown("Not sure if you can apply for a specific Indian scheme? Select one to verify your eligibility.")
        
        if not df.empty:
            selected_name = st.selectbox("Select Scholarship Program", df['Name'].sort_values().unique().tolist())
            selected_scholarship = df[df['Name'] == selected_name].iloc[0]
            
            st.markdown("---")
            st.markdown(f"**Checking eligibility for: {selected_name}**")
            
            is_income_ok = user_income <= selected_scholarship['Income_Limit']
            st.markdown(f"{'✅' if is_income_ok else '❌'} **Income limit**: Limit is ₹{selected_scholarship['Income_Limit']:,} (You: ₹{user_income:,})")

            is_cgpa_ok = user_cgpa >= selected_scholarship['Min_CGPA']
            st.markdown(f"{'✅' if is_cgpa_ok else '❌'} **Min CGPA**: Required {selected_scholarship['Min_CGPA']} (You: {user_cgpa})")
            
            is_cat_ok = selected_scholarship['Category'] in ['All', user_category]
            st.markdown(f"{'✅' if is_cat_ok else '❌'} **Category**: Required {selected_scholarship['Category']} (You: {user_category})")
            
            is_course_ok = selected_scholarship['Course'] in ['All', user_course]
            st.markdown(f"{'✅' if is_course_ok else '⚠️'} **Course Match**: Preferred {selected_scholarship['Course']} (You: {user_course})")
            
            if is_income_ok and is_cgpa_ok and is_cat_ok:
                st.success(f"You meet the strict requirements for '{selected_name}'! You are eligible to apply.")
            else:
                st.error("You do not meet the strict requirements (Income, CGPA, or Category) for this scholarship.")

    with tab4:
        st.subheader("🤖 SmartScholar AI Assistant")
        st.markdown("Have questions about finding scholarships, documentation, or need essay tips? Ask the AI!")
        
        if "messages" not in st.session_state:
            st.session_state.messages = [{"role": "assistant", "content": "Hello! I can help you understand Indian government scholarship requirements (like NSP, Central Sector). What's your question?"}]

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if prompt := st.chat_input("E.g: 'scholarships for cybersecurity'"):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            response = get_ai_response(prompt, df)

            st.session_state.messages.append({"role": "assistant", "content": response})
            with st.chat_message("assistant"):
                st.markdown(response)

def login_view():
    st.header("🔑 Login / Sign Up")
    st.markdown("Create an account to save your profile preferences and get personalized SmartScholar recommendations.")
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Mobile Login (OTP Demo)")
        name = st.text_input("Full Name")
        mobile = st.text_input("Mobile Number (+91)")
        email = st.text_input("Email Address (for simulation)")
        if st.button("Send OTP & Login", use_container_width=True):
            if name and email and mobile:
                db.create_user(name, email, mobile, 'mobile')
                st.session_state.logged_in = True
                st.session_state.user_email = email
                st.session_state.current_view = "Dashboard"
                st.rerun()
            else:
                st.error("Please fill all fields.")
                
    with col2:
        st.subheader("Or continue with")
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔴 Sign in with Google", use_container_width=True):
            db.create_user("Google User", "google@example.com", "", "google")
            st.session_state.logged_in = True
            st.session_state.user_email = "google@example.com"
            st.session_state.current_view = "Dashboard"
            st.rerun()
        if st.button("🔵 Sign in with Microsoft", use_container_width=True):
            db.create_user("Microsoft User", "microsoft@example.com", "", "microsoft")
            st.session_state.logged_in = True
            st.session_state.user_email = "microsoft@example.com"
            st.session_state.current_view = "Dashboard"
            st.rerun()
        if st.button("🔵 Sign in with Facebook", use_container_width=True):
            db.create_user("Facebook User", "facebook@example.com", "", "facebook")
            st.session_state.logged_in = True
            st.session_state.user_email = "facebook@example.com"
            st.session_state.current_view = "Dashboard"
            st.rerun()

def profile_settings_view():
    st.header("👤 Profile & Settings")
    if not st.session_state.logged_in:
        st.warning("You must be logged in to view this page.")
        return

    user = db.get_user_by_email(st.session_state.user_email)
    if not user:
        st.error("User profile not found!")
        return

    st.subheader(f"Welcome, {user['name']}!")
    
    st.markdown("### Profile Information")
    st.caption("This data will be used to automatically personalize your SmartScholar dashboard.")
    
    courses = ['Engineering', 'Medical', 'Arts', 'Science', 'Commerce', 'Law', 'Computer Science', 'Business']
    states = [
        'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 
        'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka', 
        'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 
        'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 
        'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal'
    ]
    categories = ['General', 'OBC', 'SC', 'ST', 'Minority']
    genders = ['Male', 'Female']
    
    c1, c2 = st.columns(2)
    with c1:
        new_course = st.selectbox("Course", courses, index=courses.index(user['course']) if user.get('course') in courses else 0)
        new_state = st.selectbox("State", states, index=states.index(user['state']) if user.get('state') in states else 0)
        new_cat = st.selectbox("Category", categories, index=categories.index(user['category']) if user.get('category') in categories else 0)
    with c2:
        new_gender = st.selectbox("Gender", genders, index=genders.index(user['gender']) if user.get('gender') in genders else 0)
        new_inc = st.number_input("Family Annual Income (₹)", min_value=0.0, value=float(user['income']) if user.get('income') else 250000.0, step=25000.0)
        new_cgpa = st.number_input("CGPA", min_value=0.0, max_value=10.0, value=float(user['cgpa']) if user.get('cgpa') else 7.5, step=0.1)

    if st.button("Save Profile"):
        db.update_user_profile(user['email'], new_state, new_course, new_cgpa, new_inc, new_cat, new_gender)
        st.success("Profile updated successfully! Check your Dashboard for updated matches.")

    st.markdown("---")
    st.markdown("### Notification Preferences")
    wa_pref = st.checkbox("Receive scholarship updates via WhatsApp", value=bool(user['whatsapp_notif']))
    em_pref = st.checkbox("Receive scholarship updates via Email", value=bool(user['email_notif']))
    
    if st.button("Save Preferences"):
        db.update_user_settings(user['email'], 1 if wa_pref else 0, 1 if em_pref else 0)
        st.success("Communication preferences saved!")
        
    st.markdown("---")
    if st.button("Logout", type="primary"):
        st.session_state.logged_in = False
        st.session_state.user_email = ""
        st.session_state.current_view = "Dashboard"
        st.rerun()

# --- MAIN APP ROUTING ---
def main():
    local_css()
    df = load_data()
    
    st.sidebar.title("🌍 Navigation")
    
    view_options = ["Dashboard"]
    if st.session_state.logged_in:
        view_options.extend(["👤 Profile & Settings"])
    else:
        view_options.extend(["🔑 Login / Signup"])

    if st.session_state.current_view not in view_options:
        st.session_state.current_view = "Dashboard"
        
    selected_view = st.sidebar.radio("Go to", view_options, index=view_options.index(st.session_state.current_view))
    st.session_state.current_view = selected_view
    
    global u_data
    u_data = None
    if st.session_state.logged_in:
        u_data = db.get_user_by_email(st.session_state.user_email)
        if u_data:
            st.sidebar.success(f"Hi {u_data['name']}! Your profile is loaded.")
            
    st.sidebar.markdown("---")

    if df.empty:
        st.error("Missing scholarship data. Please run `generate_data.py`.")
        return

    if selected_view == "Dashboard":
        dashboard_view(df)
    elif selected_view == "🔑 Login / Signup":
        login_view()
    elif selected_view == "👤 Profile & Settings":
        profile_settings_view()

if __name__ == "__main__":
    main()
