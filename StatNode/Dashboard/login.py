import streamlit as st

def render_login_page():
    """
    Renders a stunning, premium glassmorphism login screen with statnode design aesthetics.
    Returns True if authenticated, False otherwise.
    """
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.markdown("""
            <style>
            @import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,600;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

            #MainMenu, footer, header { visibility: hidden; }
            section[data-testid="stSidebar"] { display: none; }
            
            .stApp {
                background: linear-gradient(135deg, #f0fdf4 0%, #e6f4ea 50%, #f4f7f4 100%);
                font-family: 'Plus Jakarta Sans', sans-serif;
            }
            
            .block-container {
                max-width: 1060px !important;
                padding-top: 3.5rem !important;
                padding-bottom: 3.5rem !important;
            }

            /* Left Hero Panel */
            .login-hero {
                background: linear-gradient(145deg, #164e27 0%, #0e3818 50%, #08240f 100%);
                padding: 3.2rem 2.8rem;
                color: #ffffff !important;
                position: relative;
                overflow: hidden;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                border-radius: 22px;
                box-shadow: 0 20px 40px -15px rgba(14, 56, 24, 0.3);
                min-height: 490px;
            }
            
            .hero-glow-1 {
                position: absolute;
                top: -80px;
                right: -60px;
                width: 280px;
                height: 280px;
                background: rgba(74, 222, 128, 0.22);
                border-radius: 50%;
                filter: blur(60px);
            }
            
            .hero-glow-2 {
                position: absolute;
                bottom: -80px;
                left: -40px;
                width: 260px;
                height: 260px;
                background: rgba(34, 197, 94, 0.18);
                border-radius: 50%;
                filter: blur(60px);
            }

            .hero-brand {
                font-family: 'Fraunces', serif;
                font-size: 1.6rem;
                font-weight: 600;
                color: #ffffff !important;
                display: flex;
                align-items: center;
                gap: 10px;
                letter-spacing: -0.02em;
                position: relative;
                z-index: 2;
            }

            .hero-content {
                position: relative;
                z-index: 2;
                margin-top: 2rem;
                margin-bottom: 2rem;
            }

            .hero-title {
                font-family: 'Fraunces', serif;
                font-size: 3rem;
                line-height: 1.08;
                font-weight: 600;
                color: #ffffff !important;
                margin: 0 0 16px 0;
                letter-spacing: -0.02em;
            }
            
            .hero-title em {
                font-style: italic;
                color: #86efac !important;
            }

            .hero-desc {
                font-size: 0.98rem;
                color: rgba(255, 255, 255, 0.88) !important;
                line-height: 1.6;
                max-width: 36ch;
                margin: 0 0 1.8rem 0;
            }

            .hero-features {
                display: flex;
                flex-direction: column;
                gap: 10px;
                position: relative;
                z-index: 2;
            }

            .feature-pill {
                display: inline-flex;
                align-items: center;
                gap: 8px;
                background: rgba(255, 255, 255, 0.12);
                border: 1px solid rgba(255, 255, 255, 0.22);
                padding: 6px 14px;
                border-radius: 99px;
                font-size: 0.82rem;
                font-weight: 500;
                color: #dcfce7 !important;
                width: fit-content;
            }

            /* Right Form Section Styling Fix */
            .form-card-container {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 22px;
                padding: 2.2rem 2rem;
                box-shadow: 0 15px 35px -10px rgba(0, 0, 0, 0.05);
            }

            div[data-testid="stForm"] {
                border: none !important;
                background: transparent !important;
                padding: 0 !important;
                box-shadow: none !important;
            }

            div[data-testid="stTextInput"] {
                margin-bottom: 1.2rem !important;
            }

            div[data-testid="stTextInput"] input {
                border: 1.5px solid #cbd5e1 !important;
                border-radius: 12px !important;
                padding: 0.75rem 1rem !important;
                font-size: 0.95rem !important;
                background-color: #ffffff !important;
                color: #0f172a !important;
                width: 100% !important;
                box-sizing: border-box !important;
            }

            div[data-testid="stTextInput"] input:focus {
                border-color: #16a34a !important;
                box-shadow: 0 0 0 3.5px rgba(22, 163, 74, 0.15) !important;
            }

            div[data-testid="stFormSubmitButton"] {
                margin-top: 0.5rem !important;
            }

            div[data-testid="stFormSubmitButton"] button {
                background: linear-gradient(135deg, #16a34a 0%, #15803d 100%) !important;
                color: #ffffff !important;
                border: none !important;
                border-radius: 12px !important;
                padding: 0.8rem 1rem !important;
                font-weight: 600 !important;
                font-size: 1.05rem !important;
                box-shadow: 0 6px 20px -4px rgba(22, 163, 74, 0.4) !important;
                transition: all 0.2s ease !important;
                width: 100% !important;
            }

            div[data-testid="stFormSubmitButton"] button:hover {
                transform: translateY(-1px);
                box-shadow: 0 10px 25px -4px rgba(22, 163, 74, 0.5) !important;
            }
            </style>
        """, unsafe_allow_html=True)

        col_hero, col_form = st.columns([1.1, 1], gap="large")

        with col_hero:
            st.markdown("""
                <div class="login-hero">
                    <div class="hero-glow-1"></div>
                    <div class="hero-glow-2"></div>
                    <div class="hero-brand">
                        🌱 <span>statnode</span>
                    </div>
                    <div class="hero-content">
                        <div style="text-transform: uppercase; letter-spacing: 0.14em; font-size: 11px; font-weight: 700; color: #86efac; margin-bottom: 10px;">
                            PRECISION AGRICULTURE PLATFORM
                        </div>
                        <h1 class="hero-title">
                            Grow with<br><em>confidence.</em>
                        </h1>
                        <p class="hero-desc">
                            Real-time soil health monitoring, 3D Kriging spatial AI, and automated CARDI agronomic prescriptions for farmland communities.
                        </p>
                        <div class="hero-features">
                            <div class="feature-pill">📍 2D & 3D Spatial GIS Pipeline</div>
                            <div class="feature-pill">🌾 CARDI Variable-Rate Recommendations</div>
                            <div class="feature-pill">🧪 LOOCV Statistical Validation</div>
                        </div>
                    </div>
                    <div style="font-size: 0.8rem; color: rgba(255,255,255,0.7); position: relative; z-index: 2;">
                        &copy; 2026 statnode &middot; Secure Agronomic Portal
                    </div>
                </div>
            """, unsafe_allow_html=True)

        with col_form:
            st.markdown("""
                <div class="form-card-container">
                    <div style="text-transform: uppercase; letter-spacing: 0.14em; font-size: 11px; font-weight: 700; color: #16a34a; margin-bottom: 6px;">
                        ADMIN PORTAL
                    </div>
                    <h2 style="font-family: 'Fraunces', serif; font-size: 2.1rem; margin: 0 0 6px 0; color: #0f172a; font-weight: 600;">
                        Welcome back
                    </h2>
                    <p style="color: #64748b; font-size: 0.92rem; margin: 0 0 1.5rem 0;">
                        Sign in to access your farmland spatial workspace.
                    </p>
            """, unsafe_allow_html=True)

            with st.form("login_form", clear_on_submit=False):
                email = st.text_input("Email Address", value="", placeholder="Enter your email")
                password = st.text_input("Password", type="password", value="", placeholder="Enter your password")
                submit_button = st.form_submit_button("Sign In to Dashboard ➔", use_container_width=True)

                if submit_button:
                    if email.lower().strip() == "admin@statnode" and password == "admin":
                        st.session_state.authenticated = True
                        st.rerun()
                    else:
                        st.error("⚠️ Invalid email or password. Please try again.")

            st.markdown("</div>", unsafe_allow_html=True)

        return False

    return True

def render_logout_button():
    """
    Renders sign-out button in sidebar.
    """
    st.sidebar.markdown("🔒 **Admin Logged In** (`Admin@statnode`)")
    if st.sidebar.button("🚪 Sign Out / Logout", use_container_width=True):
        st.session_state.authenticated = False
        st.rerun()