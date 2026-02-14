import flet as ft
import model_logic
import time
import database_helper
from localization import get_text

def main(page: ft.Page):
    # --- CONFIGURATION ---
    page.title = "Bantay-Kalusugan AI"
    page.theme_mode = "light"
    page.window_width = 360
    page.window_height = 800
    page.scroll = "auto"
    page.horizontal_alignment = "stretch"
    page.bgcolor = "#F0F2F5"

    # --- SESSION DATA ---
    app_state = {"language": "en", "user_id": None}
    survey_data = {
        "baranggay": "", "personal_history": [], "family_history": [], "bmi": 0, "last_score": None,
        "rice": "", "sugar": "", "processed": "", "fruits_veg": "",
        "exercise": "", "smoke": "", "alcohol": "", "cost_barrier": "", "education": ""
    }
    user_data = {"age": None, "sex": None, "ses": None}

    def btn_w():
        # responsive button width — keep mobile feel (max 320) and respect padding
        w = page.width or page.window_width or 360
        return max(160, min(320, int(w) - 40))

    # track current visible screen so we can rebuild it on resize
    current_screen = ["splash"]
    auth_state = {"is_new_user": False}  # Track if user is new or returning

    def navigate(content):
        page.clean()
        page.add(content)
        page.update()

    def _back_button(target_func):
        """Return an IconButton that navigates to target_func when clicked."""
        return ft.IconButton(icon=ft.Icon("arrow_back"), on_click=lambda e: target_func())

    def _rebuild_current_view():
        # Re-render the active view so controls recompute sizes (called on resize)
        s = current_screen[0]
        if s == "entry":
            show_entry()
        elif s == "signup":
            show_signup()
        elif s == "login":
            show_login()
        elif s == "consent":
            show_consent()
        elif s == "register":
            show_register()
        elif s == "dashboard":
            show_dashboard()
        elif s == "survey_p1":
            show_survey_p1()
        elif s == "survey_p2":
            show_survey_p2()
        elif s == "survey_p3":
            show_survey_p3()
        elif s == "survey_p4":
            show_survey_p4()
        elif s == "result":
            show_result()
        elif s == "explain":
            show_explanation()
        elif s == "wellness":
            show_wellness()

    def _on_resize(e):
        # avoid rebuilding splash (keeps loading flow intact)
        if current_screen[0] != "splash":
            _rebuild_current_view()

    page.on_resize = _on_resize
    
    def show_error(message):
        """Display error message using snack bar"""
        page.snack_bar = ft.SnackBar(ft.Text(message))
        page.snack_bar.open = True
        page.update()

    # --- 1. SPLASH SCREEN ---
    def show_splash():
        current_screen[0] = "splash"
        page.add(
            ft.Container(
                expand=True, content=ft.Column([
                    ft.Image(src="assets/logo.png", width=48, height=48),
                    ft.Text(get_text("app_title", app_state["language"]), size=24, weight="bold", color="blue800"),
                    ft.ProgressRing(width=24, stroke_width=3),
                ], alignment="center", horizontal_alignment="center")
            )
        )
        time.sleep(2) # Loading simulation
        show_entry()

    # --- 2. ENTRY SCREEN (New User / Returning User) ---
    def show_entry():
        current_screen[0] = "entry"
        lang = app_state["language"]
        
        def go_signup(e):
            auth_state["is_new_user"] = True
            show_signup()
        
        def go_login(e):
            auth_state["is_new_user"] = False
            show_login()
        
        view = ft.Column([
            ft.AppBar(title=ft.Text(get_text("app_title", lang), size=16), bgcolor="blue800", color="white"),
            ft.Container(
                expand=True,
                padding=20,
                content=ft.Column([
                    ft.Icon("health_and_safety", size=48, color="blue800"),
                    ft.Text(get_text("welcome", lang), size=22, weight="bold", color="blue800", text_align="center"),
                    ft.Container(height=25),
                    ft.FilledButton(
                        get_text("new_user", lang),
                        on_click=go_signup,
                        width=btn_w(),
                        height=44,
                        style=ft.ButtonStyle(bgcolor="blue800")
                    ),
                    ft.Container(height=12),
                    ft.OutlinedButton(
                        get_text("returning_user", lang),
                        on_click=go_login,
                        width=btn_w(),
                        height=44
                    ),
                ], alignment="center", horizontal_alignment="center", spacing=15, expand=True)
            )
        ], expand=True)
        navigate(view)
    
    # --- 3. SIGN UP SCREEN (New User Demographics) ---
    def show_signup():
        current_screen[0] = "signup"
        lang = app_state["language"]
        
        display_name_in = ft.TextField(label="Display Name", max_length=30)
        email_in = ft.TextField(label=get_text("email", lang) if get_text("email", lang) != "email" else "Email", keyboard_type="email")
        # inline error labels
        display_name_err = ft.Text("", size=11, color="red")
        email_err = ft.Text("", size=11, color="red")
        password_in = ft.TextField(label=get_text("password", lang) if get_text("password", lang) != "password" else "Password", password=True, can_reveal_password=True)
        password_err = ft.Text("", size=11, color="red")
        confirm_pwd_in = ft.TextField(label=get_text("confirm_password", lang) if get_text("confirm_password", lang) != "confirm_password" else "Confirm Password", password=True, can_reveal_password=True)
        confirm_err = ft.Text("", size=11, color="red")
        age_in = ft.TextField(label=get_text("age", lang), keyboard_type="number")
        age_err = ft.Text("", size=11, color="red")
        sex_err = ft.Text("", size=11, color="red")
        ses_err = ft.Text("", size=11, color="red")
        # Track dropdown selections explicitly by assigning handlers (avoid constructor arg)
        sex_value = {"v": None}
        def _sex_changed(e):
            sex_value["v"] = e.control.value

        sex_in = ft.Dropdown(label=get_text("sex", lang), options=[
            ft.dropdown.Option(get_text("male", lang)), 
            ft.dropdown.Option(get_text("female", lang))
        ])
        sex_in.on_change = _sex_changed

        ses_value = {"v": None}
        def _ses_changed(e):
            ses_value["v"] = e.control.value

        ses_in = ft.Dropdown(label=get_text("income", lang), options=[
            ft.dropdown.Option(get_text("low", lang)), 
            ft.dropdown.Option(get_text("middle", lang)), 
            ft.dropdown.Option(get_text("high", lang))
        ])
        ses_in.on_change = _ses_changed

        # Maps to normalize localized dropdown labels to canonical DB values
        sex_map = {
            get_text("male", lang): "Male",
            get_text("female", lang): "Female",
        }
        ses_map = {
            get_text("low", lang): "Low",
            get_text("middle", lang): "Middle",
            get_text("high", lang): "High",
        }
        def validate_display_name(name):
            if not name or not isinstance(name, str):
                return False, "Display name cannot be empty"
            name = name.strip()
            if len(name) < 2:
                return False, "Display name too short"
            if len(name) > 30:
                return False, "Display name too long (max 30 chars)"
            if any(ord(c) < 32 for c in name):
                return False, "Display name contains invalid characters"
            return True, ""

        def validate_username(name):
            """Username / user code validators: letters, numbers, underscores only; 3-20 chars; no spaces."""
            if not name or not isinstance(name, str):
                return False, "Username cannot be empty"
            if len(name) < 3:
                return False, "Username must be at least 3 characters"
            if len(name) > 20:
                return False, "Username cannot exceed 20 characters"
            if " " in name:
                return False, "Username cannot contain spaces"
            import re
            if not re.match(r'^[A-Za-z0-9_]+$', name):
                return False, "Username may only contain letters, numbers, and underscores"
            # uniqueness check placeholder (requires DB call)
            return True, ""
        
        def validate_email(email):
            """Validate email format with detailed errors."""
            if not email or not isinstance(email, str):
                return False, "Email cannot be empty"
            email = email.strip()
            if " " in email:
                return False, "Email cannot contain spaces"
            if len(email) < 5:
                return False, "Email is too short"
            if len(email) > 100:
                return False, "Email is too long (max 100 chars)"
            if "@" not in email:
                return False, "Email must contain @"
            parts = email.split("@")
            if len(parts) != 2 or not parts[0] or not parts[1]:
                return False, "Invalid email format"
            if "." not in parts[1]:
                return False, "Email domain must contain a dot"
            if parts[1].startswith(".") or parts[1].endswith("."):
                return False, "Invalid email domain"
            return True, ""
        
        def validate_password(pwd):
            """Check password strength: min 6 chars, mix of letters and numbers."""
            if not pwd or not isinstance(pwd, str):
                return False, "Password cannot be empty"
            # No leading/trailing spaces
            if pwd.strip() != pwd:
                return False, "Password cannot start or end with a space"
            if len(pwd) < 8:
                return False, "Password must be at least 8 characters"
            if len(pwd) > 50:
                return False, "Password is too long (max 50 chars)"
            if not any(c.isdigit() for c in pwd):
                return False, "Password must contain at least one number"
            if not any(c.isalpha() for c in pwd):
                return False, "Password must contain at least one letter"
            return True, ""
        
        def validate_age(age_str):
            """Validate age input."""
            if not age_str or not isinstance(age_str, str):
                return False, "Age cannot be empty"
            try:
                age = int(age_str.strip())
                # Research-specified range
                if age < 18:
                    return False, "Age must be at least 18"
                if age > 65:
                    return False, "Age must be 65 or younger"
                return True, ""
            except ValueError:
                return False, "Age must be a valid number"
        
        def proceed(e):
            errors = []
            print("[signup] button pressed")
            print("[signup] inputs:", {
                "display_name": display_name_in.value,
                "email": email_in.value,
                "password_set": bool(password_in.value),
                "confirm": bool(confirm_pwd_in.value),
                "age": age_in.value,
                "sex_onchange": sex_value.get("v"),
                "sex_direct": getattr(sex_in, 'value', None),
                "ses_onchange": ses_value.get("v"),
                "ses_direct": getattr(ses_in, 'value', None)
            })
            # clear inline errors
            display_name_err.value = ""
            email_err.value = ""
            password_err.value = ""
            confirm_err.value = ""
            age_err.value = ""
            sex_err.value = ""
            ses_err.value = ""
            page.update()

            # Validate display name only if provided
            if display_name_in.value:
                dn_valid, dn_error = validate_display_name(display_name_in.value)
                if not dn_valid:
                    display_name_err.value = dn_error
                    errors.append(dn_error)

            # Validate email
            email_valid, email_error = validate_email(email_in.value)
            if not email_valid:
                email_err.value = email_error
                errors.append(email_error)
            elif database_helper.email_exists(email_in.value):
                errors.append("Email already registered")

            # Validate password
            pwd_valid, pwd_error = validate_password(password_in.value)
            if not pwd_valid:
                password_err.value = pwd_error
                errors.append(pwd_error)

            # Validate confirm password
            if not confirm_pwd_in.value:
                confirm_err.value = "Please confirm your password"
                errors.append("Please confirm your password")
            elif password_in.value != confirm_pwd_in.value:
                confirm_err.value = "Passwords don't match"
                errors.append("Passwords don't match")

            # Validate age
            age_valid, age_error = validate_age(age_in.value)
            if not age_valid:
                age_err.value = age_error
                errors.append(age_error)

            # Validate sex (fallback to direct control value if onchange not fired)
            selected_sex_raw = sex_value.get("v") or (sex_in.value if hasattr(sex_in, 'value') else None)
            if not selected_sex_raw:
                sex_err.value = "Sex/Gender required"
                errors.append("Sex/Gender required")

            # Validate SES/Income (fallback)
            selected_ses_raw = ses_value.get("v") or (ses_in.value if hasattr(ses_in, 'value') else None)
            if not selected_ses_raw:
                ses_err.value = "Income level required"
                errors.append("Income level required")

            if errors:
                print("[signup] validation errors:", errors)
                page.update()
                show_error("\n".join(errors))
            else:
                # Create new user in database with email & password
                user_data["age"] = int(age_in.value.strip())
                # Normalize localized values to canonical ones expected by DB
                selected_sex = selected_sex_raw
                selected_ses = selected_ses_raw
                user_data["sex"] = sex_map.get(selected_sex, selected_sex)
                user_data["ses"] = ses_map.get(selected_ses, selected_ses)
                user_data["display_name"] = display_name_in.value.strip() if display_name_in.value else None

                print("[signup] normalized:", {"sex": user_data["sex"], "ses": user_data["ses"], "display_name": user_data["display_name"]})

                user_id, user_code, user_email = database_helper.create_user(
                    email_in.value.strip(), 
                    password_in.value, 
                    user_data["age"], 
                    user_data["sex"], 
                    user_data["ses"],
                    user_data["display_name"]
                )

                print(f"[signup] create_user returned: {user_id}, {user_code}, {user_email}")

                if user_id and user_code and user_email:
                    app_state["user_id"] = user_id
                    app_state["user_code"] = user_code
                    app_state["user_email"] = user_email
                    app_state["display_name"] = user_data["display_name"]
                    show_consent()
                else:
                    show_error("Error creating account. Please try again or contact support.")
        
        input_width = max(280, min(320, (page.width or page.window_width) - 30))

        view = ft.Column([
            ft.AppBar(leading=_back_button(show_entry), title=ft.Text(get_text("sign_up", lang), size=16), bgcolor="blue800", color="white"),
            ft.Container(padding=12, expand=True, content=ft.Column([
                ft.Text(get_text("signup_description", lang), size=12, color="grey"),
                ft.Container(height=8),
                ft.Container(width=input_width, content=display_name_in),
                ft.Container(width=input_width, content=display_name_err),
                ft.Container(width=input_width, content=email_in),
                ft.Container(width=input_width, content=email_err),
                ft.Container(width=input_width, content=password_in),
                ft.Container(width=input_width, content=password_err),
                ft.Container(width=input_width, content=confirm_pwd_in),
                ft.Container(width=input_width, content=confirm_err),
                ft.Divider(),
                ft.Text("Demographics", size=11, weight="bold", color="grey"),
                ft.Container(width=input_width, content=age_in),
                ft.Container(width=input_width, content=age_err),
                ft.Container(width=input_width, content=sex_in),
                ft.Container(width=input_width, content=sex_err),
                ft.Container(width=input_width, content=ses_in),
                ft.Container(width=input_width, content=ses_err),
                ft.Container(height=15),
                ft.FilledButton(get_text("continue", lang), on_click=proceed, width=min(300, input_width), height=44)
            ], spacing=8, scroll="auto"))
        ])
        navigate(view)
    
    # --- 4. LOGIN SCREEN (Returning User) ---
    def show_login():
        current_screen[0] = "login"
        lang = app_state["language"]
        email_in = ft.TextField(label=get_text("email", lang) if get_text("email", lang) != "email" else "Email", keyboard_type="email")
        password_in = ft.TextField(label=get_text("password", lang) if get_text("password", lang) != "password" else "Password", password=True, can_reveal_password=True)
        
        def login(e):
            errors = []
            
            # Validate inputs
            if not email_in.value or not isinstance(email_in.value, str):
                errors.append("Email is required")
            if not password_in.value or not isinstance(password_in.value, str):
                errors.append("Password is required")
            
            if errors:
                show_error("\n".join(errors))
                return
            
            try:
                # Try email/password login
                user = database_helper.get_user_by_email(email_in.value)
                if user and database_helper.verify_password(password_in.value, user[1]):
                    app_state["user_id"] = user[0]
                    app_state["user_email"] = email_in.value
                    user_data["age"] = user[2]
                    user_data["sex"] = user[3]
                    user_data["ses"] = user[4]
                    # store display name if available
                    try:
                        app_state["display_name"] = user[5]
                    except Exception:
                        app_state["display_name"] = None
                    show_dashboard()
                else:
                    show_error("Invalid email or password")
            except Exception as e:
                print(f"Login error: {e}")
                show_error("An error occurred during login. Please try again.")
        
        input_width = max(280, min(320, (page.width or page.window_width) - 30))
        
        view = ft.Column([
            ft.AppBar(leading=_back_button(show_entry), title=ft.Text(get_text("login", lang), size=16), bgcolor="blue800", color="white"),
            ft.Container(
                expand=True,
                padding=15,
                content=ft.Column([
                    ft.Icon("account_circle", size=48, color="blue800"),
                    ft.Text(get_text("welcome_back", lang), size=20, weight="bold", color="blue800", text_align="center"),
                    ft.Container(height=20),
                    ft.Container(width=input_width, content=email_in),
                    ft.Container(width=input_width, content=password_in),
                    ft.Container(height=15),
                    ft.FilledButton(get_text("login", lang), on_click=login, width=min(300, input_width), height=44),
                    ft.Container(height=15),
                    ft.TextButton(
                        "Create New Account",
                        on_click=lambda e: show_entry()
                    ),
                ], alignment="center", horizontal_alignment="center", spacing=12, expand=True)
            )
        ], expand=True)
        navigate(view)

    # --- 5. LANGUAGE & CONSENT ---
    def show_consent():
        current_screen[0] = "consent"
        consent_check = ft.Checkbox(label=get_text("agree", app_state["language"]))
        
        def change_lang(e, lang):
            app_state["language"] = lang
            show_consent()  # Rebuild screen with new language
        
        def proceed(e):
            if consent_check.value: 
                # Log consent for this user (user already created in signup)
                database_helper.save_consent(app_state["user_id"], app_state["language"])
                show_register()
            else: 
                show_error(get_text("agree", app_state["language"]))

        lang = app_state["language"]
        view = ft.Column([
            ft.AppBar(leading=_back_button(show_signup), title=ft.Text(get_text("ethics_gate", lang), size=16), bgcolor="blue800", color="white"),
            ft.Container(padding=12, content=ft.Column([
                # Language toggle
                ft.Row([
                    ft.Text(get_text("language", lang), size=12, weight="bold"),
                    ft.TextButton(get_text("english", lang), 
                                 on_click=lambda e: change_lang(e, "en"),
                                 style=ft.ButtonStyle(color="blue800" if lang == "en" else "grey")),
                    ft.Text("/", size=11),
                    ft.TextButton(get_text("tagalog", lang),
                                 on_click=lambda e: change_lang(e, "tl"),
                                 style=ft.ButtonStyle(color="blue800" if lang == "tl" else "grey")),
                ], alignment="center", spacing=5),
                ft.Container(height=10),
                ft.Text(get_text("informed_consent", lang), size=16, weight="bold"),
                ft.Container(height=220, width=(page.width-30 if page.width else page.window_width-30), border=ft.Border.all(1, "grey"), border_radius=8, padding=8, 
                             content=ft.Column([ft.Text(get_text("consent_text", lang), size=11)], scroll="auto")),
                ft.Text(get_text("not_medical", lang), color="red", weight="bold", size=11),
                consent_check,
                ft.FilledButton(get_text("continue", lang), on_click=proceed, width=btn_w(), height=44)
            ], spacing=12))
        ])
        navigate(view)

    # --- 6. REGISTER CONFIRMATION (Show User Code) ---
    def show_register():
        current_screen[0] = "register"
        lang = app_state["language"]
        
        def go_dashboard(e):
            show_dashboard()
        
        email_display = app_state.get("user_email", "N/A")
        code_display = app_state.get("user_code", "N/A")
        
        view = ft.Column([
            ft.AppBar(leading=_back_button(show_consent), title=ft.Text(get_text("profile_creation", lang), size=16), bgcolor="blue800", color="white"),
            ft.Container(expand=True),
            ft.Container(
                alignment="center",
                padding=15,
                content=ft.Column([
                    ft.Icon("check_circle", size=48, color="green"),
                    ft.Text(get_text("create_account", lang), size=18, weight="bold", text_align="center"),
                    ft.Container(height=20),
                    ft.Text("Account Created!", size=12, weight="bold"),
                    ft.Container(
                        padding=12,
                        bgcolor="lightgreen",
                        border_radius=8,
                        content=ft.Column([
                            ft.Row([ft.Icon("email", size=14), ft.Text(email_display, size=12)]),
                            ft.Row([ft.Icon("verified_user", size=14), ft.Text(f"Code: {code_display}", size=12)])
                        ], spacing=4)
                    ),
                    ft.Text("Save your code for future login", size=11, color="grey", text_align="center"),
                    ft.Container(height=20),
                    ft.FilledButton(get_text("continue", lang), on_click=go_dashboard, width=btn_w(), height=44)
                ], alignment="center", horizontal_alignment="center", spacing=12)
            ),
            ft.Container(expand=True),
        ], expand=True)
        navigate(view)

    # --- 7. DASHBOARD ---
    def show_dashboard():
        current_screen[0] = "dashboard"
        lang = app_state["language"]
        score_box = ft.Text(f"{get_text('last_risk', lang)}: {survey_data['last_score']}%", size=24, weight="bold") if survey_data["last_score"] else ft.Text(get_text("no_assessment", lang))
        view = ft.Column([
            ft.AppBar(title=ft.Text(get_text("home_dashboard", lang)), bgcolor="blue800", color="white"),
            ft.Container(
                padding=20,
                width=(page.width-40 if page.width else page.window_width-40),
                content=ft.Column([
                    ft.Card(
                        elevation=2,
                        margin=8,
                        content=ft.Container(
                            padding=20,
                            width=(page.width-80 if page.width else page.window_width-80),
                            content=ft.Column([
                                ft.Text(get_text("current_health", lang)),
                                score_box,
                                ft.FilledButton(get_text("start_assessment", lang), icon="play_arrow", on_click=lambda _: show_survey_p1(), width=btn_w())
                            ])
                        )
                    ),
                    ft.Text(get_text("personalized_insights", lang), weight="bold"),
                    ft.ListTile(leading=ft.Icon("lightbulb"), title=ft.Text(get_text("daily_tip", lang)), subtitle=ft.Text(get_text("balance", lang) if lang=="en" else "Subukang mag-lakad ng mabilis araw-araw."), content_padding=8)
                ])
            )
        ])
        navigate(view)
    # --- 5. SURVEY (Multi-part) ---
    def show_survey_p1():
        current_screen[0] = "survey_p1"
        prog = ft.ProgressBar(value=0.2, color="blue800")
        input_width = max(280, min(320, (page.width or page.window_width) - 30))
        h = ft.TextField(label="Height (cm)")
        w = ft.TextField(label="Weight (kg)")
        def go(e):
            # Validate numeric input and realistic ranges
            try:
                if not h.value or not w.value:
                    show_error("Please enter both height and weight")
                    return
                height_cm = float(h.value)
                weight_kg = float(w.value)
            except ValueError:
                show_error("Height and weight must be numbers")
                return

            # Basic realistic ranges
            if height_cm <= 0 or weight_kg <= 0:
                show_error("Height and weight must be positive numbers")
                return
            if height_cm < 50 or height_cm > 272:
                show_error("Height value looks unrealistic")
                return
            if weight_kg < 20 or weight_kg > 700:
                show_error("Weight value looks unrealistic")
                return

            # Check for swapped inputs (weight entered as height and vice versa)
            # If height is very small (<100) but weight is very large (>100), likely swapped
            if height_cm < 100 and weight_kg > 120:
                show_error("It looks like height and weight may be swapped")
                return

            hm = height_cm / 100.0
            bmi = weight_kg / (hm * hm)
            if bmi < 10 or bmi > 80:
                show_error("Computed BMI looks unrealistic; check your inputs")
                return

            survey_data["bmi"] = bmi
            show_survey_p2()

        view = ft.Column([
            ft.AppBar(leading=_back_button(show_dashboard), title=ft.Text("1/4: Clinical", size=16)),
            prog,
            ft.Container(padding=12, content=ft.Column([
                ft.Text("Physical Info", size=16, weight="bold"), 
                ft.Container(width=input_width, content=h), 
                ft.Container(width=input_width, content=w), 
                ft.Container(height=15),
                ft.FilledButton("Next", on_click=go, width=min(300, input_width), height=44)
            ], spacing=10))
        ])
        navigate(view)

    def show_survey_p2():
        current_screen[0] = "survey_p2"
        prog = ft.ProgressBar(value=0.5, color="blue800")
        rice = ft.RadioGroup(content=ft.Column([ft.Radio(value="1 tasa o mas mababa", label="1 cup or less"), ft.Radio(value="2-3 tasa", label="2-3 cups"), ft.Radio(value="4 o higit pang tasa", label="4+ cups")] ))
        sugar = ft.RadioGroup(content=ft.Column([ft.Radio(value="Halos hindi", label="Rarely"), ft.Radio(value="Araw-araw", label="Daily")] ))
        def go(e):
            survey_data["rice"] = rice.value
            survey_data["sugar"] = sugar.value
            show_survey_p3()

        view = ft.Column([
            ft.AppBar(leading=_back_button(show_survey_p1), title=ft.Text("2/4: Diet", size=16)),
            prog,
            ft.Container(padding=12, content=ft.Column([
                ft.Text("Dietary Habits", size=16, weight="bold"), 
                ft.Text("Rice Intake:", size=12), 
                rice, 
                ft.Text("Sugary Drinks:", size=12), 
                sugar, 
                ft.Container(height=15),
                ft.FilledButton("Next", on_click=go, width=btn_w(), height=44)
            ], spacing=10, scroll="auto"))
        ])
        navigate(view)

    def show_survey_p3():
        current_screen[0] = "survey_p3"
        prog = ft.ProgressBar(value=0.8, color="blue800")
        smoke = ft.RadioGroup(content=ft.Row([ft.Radio(value="Oo", label="Yes"), ft.Radio(value="Hindi", label="No")] ))
        hist = ft.Checkbox(label="Family history of Diabetes/CVD?")
        def go(e):
            survey_data["smoke"] = smoke.value
            survey_data["family_history"] = ["Type 2 Diabetes"] if hist.value else []
            show_survey_p4()

        view = ft.Column([
            ft.AppBar(leading=_back_button(show_survey_p2), title=ft.Text("3/4: Habits", size=16)),
            prog,
            ft.Container(padding=12, content=ft.Column([
                ft.Text("Lifestyle", size=16, weight="bold"), 
                ft.Text("Smoking:", size=12), 
                smoke, 
                hist, 
                ft.Container(height=15),
                ft.FilledButton("Next", on_click=go, width=btn_w(), height=44)
            ], spacing=10))
        ])
        navigate(view)

    def show_survey_p4():
        current_screen[0] = "survey_p4"
        prog = ft.ProgressBar(value=1.0, color="blue800")
        cost = ft.RadioGroup(content=ft.Row([ft.Radio(value="Oo", label="Yes"), ft.Radio(value="Hindi", label="No")] ))
        def go(e):
            survey_data["cost_barrier"] = cost.value
            show_result()

        view = ft.Column([
            ft.AppBar(leading=_back_button(show_survey_p3), title=ft.Text("4/4: Fairness", size=16)),
            prog,
            ft.Container(padding=12, content=ft.Column([
                ft.Text("Social Factors", size=16, weight="bold"), 
                ft.Text("Postponed doctor visit due to cost?", size=12), 
                cost, 
                ft.Container(height=15),
                ft.FilledButton("Calculate Risk", on_click=go, width=btn_w(), height=44)
            ], spacing=10))
        ])
        navigate(view)

    # --- 6. RESULT SCREEN ---
    def show_result():
        current_screen[0] = "result"
        lang = app_state["language"]
        risk = model_logic.calculate_risk(survey_data)
        survey_data["last_score"] = risk
        
        # Save assessment to database
        database_helper.save_assessment(app_state["user_id"], survey_data, risk)
        
        color = "red" if risk > 50 else "orange" if risk > 25 else "green"
        
        view = ft.Column([
            ft.AppBar(leading=_back_button(show_dashboard), title=ft.Text(get_text("result", lang), size=16), bgcolor="blue800", color="white"),
            ft.Container(padding=15, content=ft.Column([
                ft.Text(get_text("risk_score", lang), size=14),
                ft.Text(f"{risk}%", size=48, weight="bold", color=color),
                ft.Container(height=15),
                ft.Column([
                    ft.FilledButton(get_text("explain_logic", lang), icon="psychology", width=btn_w(), on_click=lambda _: show_explanation(), height=44),
                    ft.Container(height=10),
                    ft.FilledButton(get_text("home", lang), on_click=lambda _: show_dashboard(), width=btn_w(), height=44)
                ], spacing=0, horizontal_alignment="center")
            ], horizontal_alignment="center", spacing=12, expand=True), expand=True)
        ], expand=True)
        navigate(view)

    # --- 7. EXPLANATION SCREEN (SHAP) ---
    def show_explanation():
        current_screen[0] = "explain"
        drivers = model_logic.get_shap_explanation(survey_data)
        cards = []
        card_width = (page.width-30 if page.width else page.window_width-30)
        for d in drivers:
            cards.append(
                ft.Card(
                    width=card_width,
                    elevation=1,
                    margin=5,
                    content=ft.ListTile(
                        leading=ft.Icon("info" if d['type']=="bad" else "check_circle", color="red" if d['type']=="bad" else "green", size=20),
                        title=ft.Text(f"{d['factor']}", weight="bold", size=13),
                        subtitle=ft.Text(d['desc'], size=11),
                        content_padding=10,
                        min_vertical_padding=8,
                        expand=True
                    )
                )
            )
        
        view = ft.Column([
            ft.AppBar(leading=_back_button(show_result), title=ft.Text("Explainable AI", size=16), bgcolor="blue800", color="white"),
            ft.Container(padding=12, content=ft.Column([
                ft.Text("Risk Drivers", size=16, weight="bold"),
                ft.Column(cards, spacing=8),
                ft.Container(height=12),
                ft.FilledButton("Wellness Tips", icon="lightbulb", width=btn_w(), on_click=lambda _: show_wellness(), height=44)
            ]))
        ], scroll="auto")
        navigate(view)

    # --- 8. WELLNESS TIPS ---
    def show_wellness():
        current_screen[0] = "wellness"
        drivers = model_logic.get_shap_explanation(survey_data)
        tips = [ft.Text(f"• {d['tip']}", size=12) for d in drivers if 'tip' in d]
        
        view = ft.Column([
            ft.AppBar(leading=_back_button(show_explanation), title=ft.Text("Actionable Advice", size=16), bgcolor="blue800", color="white"),
            ft.Container(padding=12, content=ft.Column([
                ft.Text("Next Steps", size=16, weight="bold"),
                *tips,
                ft.Container(height=15),
                ft.FilledButton("Back to Dashboard", width=btn_w(), on_click=lambda _: show_dashboard(), height=44)
            ], spacing=10))
        ], scroll="auto")
        navigate(view)

    show_splash()

if __name__ == "__main__":
    # run as native Flet desktop application (not the browser)
    ft.run(main)