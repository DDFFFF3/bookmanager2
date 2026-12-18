import flet as ft
import asyncio
import os
import uuid
from typing import Callable, Optional, List, Dict, Any
class BookManagerUI:
    """Professional Book Manager UI - Flet 0.86.x / 1.x Compatible"""

    def __init__(self, page: ft.Page):
        self.page = page



        # Color scheme — a warm, literary palette (deep book-leather plum +
        # antique gold) instead of a generic indigo/teal admin-dashboard
        # look, since this is specifically a book library app.
        self.primary_color = "#5B3A54"       # deep plum (book leather)
        self.primary_dark = "#432A3E"
        self.accent_color = "#C9932F"          # antique gold (gilt page edges)
        self.sidebar_bg = "#211D22"           # neutral near-black (pairs with any accent theme below)
        self.page_bg = "#F7F4EF"              # warm paper white
        self.card_colors = ["#5B3A54", "#C9932F", "#6B8F71", "#A8763F", "#4A6670"]

        # ---------- Dark mode ----------
        # A handful of theme "tokens" that the shared card/text helpers
        # read from, instead of hardcoding white/dark-grey everywhere.
        # Toggling dark_mode + calling _apply_theme_tokens() and
        # rebuilding the page (same pattern apply_theme() already uses
        # for color presets) is what actually flips the look.
        self.dark_mode: bool = False
        # Declared here (not yet meaningful) so attribute access never
        # fails before _apply_theme_tokens() sets their real values below.
        self.surface_color: str = ""
        self.surface_alt_color: str = ""
        self.text_primary: str = ""
        self.text_secondary: str = ""
        self.text_muted: str = ""
        self.border_subtle: str = ""
        self._apply_theme_tokens()

        # UI Controls (initialized in build methods)
        self.title_field: Optional[ft.TextField] = None
        self.author_field: Optional[ft.TextField] = None
        self.pages_field: Optional[ft.TextField] = None
        self.status_dropdown: Optional[ft.Dropdown] = None
        self.rating_field: Optional[ft.TextField] = None
        self.category_field: Optional[ft.TextField] = None
        self.translator_field: Optional[ft.TextField] = None
        self.publisher_field: Optional[ft.TextField] = None
        self.publish_date_field: Optional[ft.TextField] = None
        self.print_edition_field: Optional[ft.TextField] = None
        self.progress_slider: Optional[ft.Slider] = None
        self.progress_label: Optional[ft.Text] = None
        self.start_date_field: Optional[ft.TextField] = None
        self.end_date_field: Optional[ft.TextField] = None
        self.notes_field: Optional[ft.TextField] = None
        self.public_checkbox: Optional[ft.Checkbox] = None
        self.search_field: Optional[ft.TextField] = None

        # ---------- Smart search / advanced filtering ----------
        self.filters_panel_container: Optional[ft.Container] = None
        self.filter_status_dropdown: Optional[ft.Dropdown] = None
        self.filter_category_dropdown: Optional[ft.Dropdown] = None
        self.filter_min_rating_dropdown: Optional[ft.Dropdown] = None
        self.filter_sort_dropdown: Optional[ft.Dropdown] = None
        self.filter_sort_dir_button: Optional[ft.IconButton] = None
        self._filters_expanded: bool = False
        self._filters_active: bool = False
        self._facets_loaded: bool = False
        self._sort_desc: bool = False
        self.on_filter_books: Optional[Callable[[Dict[str, Any]], None]] = None
        self.on_get_facets: Optional[Callable[[], Dict[str, Any]]] = None
        self.on_find_duplicates: Optional[Callable[[], List[List[Dict[str, Any]]]]] = None

        self.books_table: Optional[ft.DataTable] = None
        self.table_empty_state: Optional[ft.Container] = None
        self.results_count_text: Optional[ft.Text] = None
        self._sidebar_nav_refs: Dict[str, Any] = {}

        # Containers wrapping the start/end date fields, so they can be
        # hidden automatically when status is "نخوانده" (unread).
        self.start_date_container: Optional[ft.Container] = None
        self.end_date_container: Optional[ft.Container] = None

        # ID of the book currently selected in the table (None = no
        # selection). Edit/Delete act on this book.
        self.selected_book_id: Optional[int] = None

        # Cover image picker: FilePicker service + the on-disk path of the
        # cover currently attached to the form (persisted into cover_path
        # when the book is saved). The small preview box in the form is
        # kept as a reference so it can be refreshed in place after a pick.
        self.cover_picker: Optional[ft.FilePicker] = None
        self._import_picker: Optional[ft.FilePicker] = None
        self.cover_preview_box: Optional[ft.Container] = None
        self.selected_cover_path: str = ""

        # Custom Shamsi (Jalali) calendar popup state; see _open_date_picker
        self._shamsi_dialog: Optional[ft.AlertDialog] = None
        self._shamsi_target: Optional[str] = None
        self._shamsi_year: Optional[int] = None
        self._shamsi_month: Optional[int] = None



        # Dashboard stat labels
        self.stat_labels: Dict[str, ft.Text] = {}

        # Reports page: "books & pages read" breakdown by day/month/year.
        # report_period holds the currently selected grouping, _reports_books
        # caches the last book list shown on the reports page (so the
        # dropdown can re-render just that section without needing a full
        # page refresh from main.py), and reading_activity_rows_container is
        # the live control whose rows get swapped on selection change.
        # Latest full book list, kept around so features that need it
        # (the AI assistant page, the "book pick" card) don't need their
        # own separate wiring from main.py — they just read this.
        self._all_books: List[Dict[str, Any]] = []
        self._reminder_shown_this_session: bool = False
        self._assistant_chat_history: List[Dict[str, str]] = []
        self.assistant_chat_list: Optional[ft.ListView] = None
        self._weekly_stat_text: Optional[ft.Text] = None

        self.report_period: str = "monthly"
        self._reports_books: List[Dict[str, Any]] = []
        self.report_period_dropdown: Optional[ft.Dropdown] = None
        self.reading_activity_rows_container: Optional[ft.Column] = None

        # Callback functions (to be set by main.py)
        self.on_add_book: Optional[Callable[[Dict[str, Any]], None]] = None
        self.on_edit_book: Optional[Callable[[Dict[str, Any]], None]] = None
        self.on_delete_book: Optional[Callable[[int], None]] = None
        self.on_search_books: Optional[Callable[[str], None]] = None
        self.on_refresh_table: Optional[Callable[[], None]] = None
        self.on_export_excel: Optional[Callable[[], None]] = None
        self.on_update_dashboard: Optional[Callable[[], None]] = None
        self.on_show_dashboard: Optional[Callable[[Any], None]] = None
        self.on_show_books: Optional[Callable[[Any], None]] = None
        self.on_show_reports: Optional[Callable[[Any], None]] = None
        self.on_show_settings: Optional[Callable[[Any], None]] = None
        self.on_apply_theme: Optional[Callable[[str, str], None]] = None
        self.on_show_assistant: Optional[Callable[[Any], None]] = None
        self.on_import_excel: Optional[Callable[[Any], None]] = None
        self.on_clear_data: Optional[Callable[[], None]] = None
        self.on_change_password: Optional[Callable[[str, str], None]] = None
        self.on_save_preferences: Optional[Callable[[Dict[str, Any]], None]] = None

        # ---------- Auto-update ----------
        self.app_version: str = "1.0.0"
        self.on_check_update: Optional[Callable[[], Any]] = None
        self.on_download_update: Optional[Callable[[Any, Callable[[float], None]], Any]] = None
        self.on_install_update: Optional[Callable[[Any], None]] = None
        self.on_get_update_history: Optional[Callable[[], List[Any]]] = None
        self.on_get_cached_versions: Optional[Callable[[], List[str]]] = None
        self.on_rollback_update: Optional[Callable[[str], None]] = None

        # ---------- First-run onboarding guide ----------
        self.on_check_onboarding_seen: Optional[Callable[[], bool]] = None
        self.on_mark_onboarding_seen: Optional[Callable[[], None]] = None

        # Preferences loaded from settings.json by main.py before first
        # render (default status for new books, notification toggle...).
        self.preferences: Dict[str, Any] = {}

        # ---------- Authentication ----------
        # Callbacks wired by main.py to whatever auth backend is active
        # (LocalAuthService today; a future ApiAuthService later). ui.py
        # never talks to auth_service directly, so swapping backends
        # later doesn't require touching this file.
        self.on_login: Optional[Callable[[str, str], None]] = None
        self.on_signup: Optional[Callable[[str, str, str, str], None]] = None
        self.on_verify_email: Optional[Callable[[str, str], None]] = None
        self.on_resend_code: Optional[Callable[[str], None]] = None
        self.on_forgot_password: Optional[Callable[[str], None]] = None
        self.on_reset_password: Optional[Callable[[str, str, str], None]] = None
        self.on_logout: Optional[Callable[[], None]] = None
        # Returns a user dict (or None) for an already-saved session, so
        # the app can skip straight to the dashboard on relaunch.
        self.on_check_session: Optional[Callable[[], Optional[Dict[str, Any]]]] = None

        # Signed-in user (set once login/session-restore succeeds).
        self.current_user: Optional[Dict[str, str]] = None
        # Email currently going through the verify-code screen.
        self._pending_verify_email: str = ""

        # Auth form field refs
        self.login_email_field: Optional[ft.TextField] = None
        self.login_password_field: Optional[ft.TextField] = None
        self.signup_username_field: Optional[ft.TextField] = None
        self.signup_email_field: Optional[ft.TextField] = None
        self.signup_password_field: Optional[ft.TextField] = None
        self.signup_confirm_field: Optional[ft.TextField] = None
        self.verify_code_field: Optional[ft.TextField] = None
        # True while a login/signup/verify request is in flight, so the
        # submit button can show a loading state and ignore double-clicks.
        self._auth_busy: bool = False

    def _apply_theme_tokens(self):
        """Sets surface/text/border tokens for the current self.dark_mode
        value. Call this, then rebuild the page (page.controls.clear();
        self._show_main_app()), to actually flip the look — same pattern
        apply_theme() already uses for color presets."""
        if self.dark_mode:
            self.page_bg = "#171317"
            self.surface_color = "#241F26"
            self.surface_alt_color = "#2C262E"
            self.text_primary = "#F3F1F5"
            self.text_secondary = "#C7C1CC"
            self.text_muted = "#9A93A0"
            self.border_subtle = "#3A333B"
        else:
            self.page_bg = "#F7F4EF"
            self.surface_color = ft.Colors.WHITE
            self.surface_alt_color = "#FAF8F5"
            self.text_primary = "#1F2937"
            self.text_secondary = "#4B5563"
            self.text_muted = "#6B7280"
            self.border_subtle = "#E5E7EB"

    def initialize(self):
        """Initialize and display the application"""
        self.page.title = "مدیریت کتاب"
        self.page.theme_mode = ft.ThemeMode.DARK if self.dark_mode else ft.ThemeMode.LIGHT
        self.page.bgcolor = self.page_bg
        self.page.padding = 0
        self.page.rtl = True

        # Sized native window (this now runs as its own desktop app, not
        # a browser tab) — big enough to show the table comfortably, but
        # still resizable/maximizable by the user.
        self.page.window.width = 1200
        self.page.window.height = 800
        self.page.window.min_width = 1000
        self.page.window.min_height = 650
        self.page.window.center()

        # Bundle a Persian-capable font locally (Vazirmatn) instead of
        # relying on a CDN font download. The default Flutter font has no
        # Persian glyphs, so without this, Persian text renders as boxes/
        # placeholder characters — especially with no_cdn=True in main.py.
        self.page.fonts = {
            "Vazirmatn": "fonts/Vazirmatn-Regular.ttf",
            "Vazirmatn-Bold": "fonts/Vazirmatn-Bold.ttf",
        }
        self.page.theme = ft.Theme(font_family="Vazirmatn")
        self.page.dark_theme = ft.Theme(font_family="Vazirmatn")

        # NOTE: do NOT also set page.scroll here. Mixing page-level scroll
        # with expand=True containers (like the splash screen below) causes
        # Flet to fail computing layout height ("unbounded height") and the
        # UI renders blank. Scrolling is handled inside _build_main_content
        # for the one region that actually needs it.


        # Show splash screen first
        self._show_splash()

    def _show_splash(self):
        """Display splash screen with loading animation"""
        splash = self._build_splash_screen()
        self.page.add(splash)
        self.page.update()

        # Transition to main app after delay
        async def transition_to_main():
            await asyncio.sleep(2.5)
            try:
                self.page.controls.clear()
                # If a previous session was saved (and the account is
                # still valid/verified), skip the login screen entirely.
                restored_user = self.on_check_session() if self.on_check_session else None
                if restored_user:
                    self.current_user = restored_user
                    self._show_main_app()
                    if self.on_update_dashboard:
                        self.on_update_dashboard()
                else:
                    self._show_login_screen()
            except Exception as exc:
                # page.run_task fires this in the background — asyncio
                # swallows exceptions here silently, which otherwise just
                # makes the app appear to close with no explanation.
                import traceback
                traceback.print_exc()
                self.page.controls.clear()
                self.page.add(
                    ft.Column(
                        controls=[
                            ft.Text("خطا در بارگذاری برنامه / App failed to load", size=20, weight=ft.FontWeight.BOLD, color="red"),
                            ft.Text(str(exc), selectable=True),
                        ],
                        scroll=ft.ScrollMode.AUTO,
                    )
                )
                self.page.update()

        self.page.run_task(transition_to_main)

    def _show_main_app(self):
        """Display the main application"""
        # content_area is a stable container whose .content gets swapped
        # by show_dashboard_page / show_books_page / show_reports_page.
        self.content_area = ft.Container(
            content=self._build_main_content(),
            expand=True,
        )
        main_layout = ft.Row(
            controls=[
                self._build_sidebar(),
                ft.VerticalDivider(width=1, color=ft.Colors.GREY_200),
                ft.Column(
                    controls=[
                        self._build_header(),
                        ft.Divider(height=1, color=ft.Colors.GREY_200),
                        self.content_area,
                    ],
                    expand=True,
                    spacing=0,
                ),
            ],
            expand=True,
            spacing=0,
        )
        self.page.add(main_layout)
        self.page.update()

        # File picker for choosing a book cover. FilePicker is a Service
        # control (not a regular visual Control), so it must be registered
        # via page.services — NOT page.overlay, which is only for visual
        # overlays like dialogs/snackbars. Adding a Service control to
        # page.overlay is what caused the "Unknown control: FilePicker"
        # error. with_data=True is used when picking (see
        # _handle_pick_cover), which reads the file bytes directly — this
        # works the same on desktop and in the browser, so no separate
        # upload/upload_dir plumbing is needed.
        self.cover_picker = ft.FilePicker()
        self.page.services.append(self.cover_picker)

        # File picker used by Settings > Data > "وارد کردن از Excel".
        self._import_picker = ft.FilePicker()
        self.page.services.append(self._import_picker)

        self.page.update()

    # ========== AUTHENTICATION SCREENS ==========
    # Login / signup / email-verification. Visually these reuse the same
    # colors, fonts, and card/shadow language as the rest of the app
    # (see _build_dashboard_cards etc.), just laid out as a two-panel
    # "branded hero + form" screen, which is the standard shape for a
    # polished commercial app's auth flow.

    def show_app_after_auth(self, user: Optional[Dict[str, str]] = None):
        """Called by main.py once login/signup+verify succeeds. Clears
        the auth screen and shows the normal application."""
        if user:
            self.current_user = user
        self.page.controls.clear()
        self._show_main_app()
        if self.on_update_dashboard:
            self.on_update_dashboard()

        already_seen = self.on_check_onboarding_seen() if self.on_check_onboarding_seen else True
        if not already_seen:
            self._show_onboarding_guide()

    def _show_onboarding_guide(self):
        """A short, quiet first-run walkthrough — a few plain cards
        explaining what's where, shown once. Deliberately NOT a mascot/
        confetti-style tour: just the app's own colors, an icon, a title,
        one line of explanation, and Skip/Next."""
        steps = [
            (
                ft.Icons.MENU_BOOK_ROUNDED,
                "به کتابخانه‌ی خودت خوش اومدی",
                "کتاب‌هاتو اینجا اضافه کن، وضعیت و امتیاز بده، و هر وقت خواستی با جستجو و فیلتر پیداشون کن.",
            ),
            (
                ft.Icons.ANALYTICS_ROUNDED,
                "گزارش‌ها",
                "از بخش «گزارشات» می‌تونی روند مطالعه‌ت رو روزانه، ماهانه یا سالانه ببینی.",
            ),
            (
                ft.Icons.AUTO_AWESOME_ROUNDED,
                "دستیار کتابخانه",
                "یک دستیار ساده‌ست که کاملاً محلی و بدون اینترنت کار می‌کنه — فقط روی داده‌های خودت جواب می‌ده.",
            ),
            (
                ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED,
                "بروزرسانی",
                "از پایین نوار کناری، هر وقت خواستی می‌تونی بررسی کنی نسخه‌ی جدیدی منتشر شده یا نه.",
            ),
        ]
        state = {"step": 0}

        icon_container = ft.Container(
            content=ft.Icon(steps[0][0], size=30, color=ft.Colors.WHITE),
            bgcolor=self.primary_color,
            border_radius=16,
            padding=16,
        )
        title_text = ft.Text(steps[0][1], size=17, weight=ft.FontWeight.BOLD, color=self.text_primary)
        body_text = ft.Text(steps[0][2], size=13, color=self.text_secondary)
        dots_row = ft.Row(controls=[], spacing=6, alignment=ft.MainAxisAlignment.CENTER)
        back_button = ft.TextButton("قبلی", on_click=lambda e: go(-1))
        next_button = ft.ElevatedButton(
            "بعدی",
            style=ft.ButtonStyle(bgcolor=self.primary_color, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=10)),
            on_click=lambda e: go(1),
        )

        def render():
            i = state["step"]
            icon_container.content.icon = steps[i][0]
            title_text.value = steps[i][1]
            body_text.value = steps[i][2]
            back_button.disabled = (i == 0)
            next_button.text = "شروع کنیم" if i == len(steps) - 1 else "بعدی"
            dots_row.controls = [
                ft.Container(
                    width=7, height=7, border_radius=4,
                    bgcolor=self.primary_color if idx == i else "#E5E7EB",
                )
                for idx in range(len(steps))
            ]
            self.page.update()

        def go(delta: int):
            if delta > 0 and state["step"] == len(steps) - 1:
                finish()
                return
            state["step"] = max(0, min(len(steps) - 1, state["step"] + delta))
            render()

        def finish():
            self._close_dialog(dialog)
            if self.on_mark_onboarding_seen:
                self.on_mark_onboarding_seen()

        dialog = ft.AlertDialog(
            modal=True,
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[ft.TextButton("رد کردن", on_click=lambda e: finish())],
                            alignment=ft.MainAxisAlignment.END,
                        ),
                        icon_container,
                        ft.Container(height=14),
                        title_text,
                        ft.Container(height=6),
                        body_text,
                        ft.Container(height=18),
                        dots_row,
                        ft.Container(height=14),
                        ft.Row(controls=[back_button, next_button], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                ),
                width=360,
                padding=6,
            ),
        )
        render()
        self._open_dialog(dialog)

    def _auth_shell(self, form_content: ft.Control) -> ft.Container:
        """Shared two-panel layout for the login/signup/verify screens:
        a branded hero panel (matches the sidebar's deep indigo + logo)
        next to the actual form, so auth feels like part of the same
        product instead of a bolted-on screen."""
        hero = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Container(
                        content=ft.Icon(ft.Icons.MENU_BOOK_ROUNDED, size=44, color=ft.Colors.WHITE),
                        bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.WHITE),
                        border_radius=18,
                        padding=20,
                    ),
                    ft.Container(height=24),
                    ft.Text("کتاب‌خانه", size=30, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(height=10),
                    ft.Text(
                        "کتابخانه شخصی خود را با یک نرم‌افزار حرفه‌ای مدیریت کنید",
                        size=14,
                        color=ft.Colors.with_opacity(0.75, ft.Colors.WHITE),
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor=self.sidebar_bg,
            padding=50,
            width=380,
            alignment=ft.Alignment.CENTER,
            expand=True,
        )

        form_card = ft.Container(
            content=ft.Column(
                controls=[form_content],
                scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                alignment=ft.MainAxisAlignment.CENTER,
                expand=True,
            ),
            padding=ft.Padding.symmetric(horizontal=60, vertical=40),
            expand=True,
            alignment=ft.Alignment.CENTER,
        )

        return ft.Container(
            content=ft.Row(controls=[hero, form_card], expand=True, spacing=0),
            bgcolor=self.surface_color,
            expand=True,
        )

    def _build_auth_banner(self, message: Optional[str], kind: str = "error") -> Optional[ft.Container]:
        """Small inline status banner used for auth error/success
        messages — same visual language as show_error/show_success, but
        inline (the SnackBar toasts don't make sense while the auth
        screen itself is what's still loading)."""
        if not message:
            return None
        is_error = kind == "error"
        color = ft.Colors.RED_600 if is_error else ft.Colors.GREEN_700
        icon = ft.Icons.ERROR_ROUNDED if is_error else ft.Icons.CHECK_CIRCLE_ROUNDED
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(icon, size=18, color=color),
                    ft.Text(message, size=13, color=color, expand=True),
                ],
                spacing=8,
            ),
            bgcolor=ft.Colors.with_opacity(0.08, color),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.25, color)),
            border_radius=10,
            padding=12,
            margin=ft.Margin.only(bottom=16),
        )

    def _auth_text_field(self, hint: str, icon, password: bool = False, on_submit=None) -> ft.TextField:
        return ft.TextField(
            hint_text=hint,
            password=password,
            can_reveal_password=password,
            prefix_icon=icon,
            border_color="#E5E7EB",
            focused_border_color=self.primary_color,
            border_radius=10,
            bgcolor=self.surface_color,
            text_size=14,
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=14),
            on_submit=on_submit,
        )

    # ---------------- Login ----------------

    def _show_login_screen(self, error: Optional[str] = None, info: Optional[str] = None):
        self._auth_busy = False
        self.page.controls.clear()
        self.page.add(self._auth_shell(self._build_login_form(error, info)))
        self.page.update()

    def show_login_error(self, message: str):
        self._auth_busy = False
        self._show_login_screen(error=message)

    def show_login_screen(self, info: Optional[str] = None):
        """Public entry point main.py can call directly (e.g. after
        logout, or after a successful email verification)."""
        self._show_login_screen(info=info)

    def _build_login_form(self, error: Optional[str] = None, info: Optional[str] = None) -> ft.Column:
        self.login_email_field = self._auth_text_field("ایمیل شما", ft.Icons.EMAIL_ROUNDED)
        self.login_password_field = self._auth_text_field(
            "رمز عبور", ft.Icons.LOCK_ROUNDED, password=True, on_submit=self._handle_login_click
        )

        login_btn = ft.ElevatedButton(
            content=ft.Row(
                controls=(
                    [ft.ProgressRing(width=16, height=16, stroke_width=2, color=ft.Colors.WHITE)]
                    if self._auth_busy else []
                ) + [ft.Text("در حال ورود..." if self._auth_busy else "ورود", size=15, weight=ft.FontWeight.W_600)],
                spacing=10,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            style=ft.ButtonStyle(
                bgcolor=self.primary_color,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding.symmetric(horizontal=20, vertical=18),
                overlay_color=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                elevation=0,
            ),
            disabled=self._auth_busy,
            on_click=self._handle_login_click,
        )

        return ft.Column(
            controls=[
                ft.Text("خوش آمدید", size=26, weight=ft.FontWeight.BOLD, color=self.text_primary),
                ft.Text("برای ادامه وارد حساب کاربری خود شوید", size=14, color=self.text_secondary),
                ft.Container(height=28),
                self._build_auth_banner(error, "error") or ft.Container(height=0),
                self._build_auth_banner(info, "success") or ft.Container(height=0),
                self._create_field_container("ایمیل", self.login_email_field),
                ft.Container(height=14),
                self._create_field_container("رمز عبور", self.login_password_field),
                ft.Container(height=18),
                login_btn,
                ft.Container(height=22),
                ft.Row(
                    controls=[
                        ft.Text("حساب کاربری ندارید؟", size=13, color=self.text_secondary),
                        ft.TextButton(
                            content=ft.Text("ثبت‌نام کنید", size=13, weight=ft.FontWeight.W_600, color=self.primary_color),
                            on_click=lambda e: self._show_signup_screen(),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=2,
                ),
            ],
            width=380,
        )

    def _handle_login_click(self, e):
        if self._auth_busy:
            return
        email = (self.login_email_field.value or "").strip() if self.login_email_field else ""
        password = self.login_password_field.value or "" if self.login_password_field else ""
        if not email or not password:
            self._show_login_screen(error="لطفاً ایمیل و رمز عبور را وارد کنید")
            return
        self._auth_busy = True
        self._show_login_screen()  # re-render with loading state on the button
        if self.on_login:
            self.on_login(email, password)

    # ---------------- Password recovery ----------------

    def show_forgot_password_screen(self, email: str = "", error: Optional[str] = None, info: Optional[str] = None):
        self._auth_busy = False
        self.reset_email_field = self._auth_text_field("ایمیل حساب", ft.Icons.EMAIL_ROUNDED)
        self.reset_email_field.value = email
        send_btn = ft.ElevatedButton(
            "ارسال کد بازیابی",
            icon=ft.Icons.MARK_EMAIL_READ_ROUNDED,
            disabled=self._auth_busy,
            on_click=self._handle_forgot_password_click,
            style=ft.ButtonStyle(bgcolor=self.primary_color, color=ft.Colors.WHITE),
        )
        content = ft.Column(
            controls=[
                ft.Text("بازیابی رمز عبور", size=24, weight=ft.FontWeight.BOLD, color=self.text_primary),
                ft.Text("ایمیل حساب خود را وارد کنید تا کد بازیابی برایتان ارسال شود.", size=13, color=self.text_secondary),
                self._build_auth_banner(error, "error") or ft.Container(height=0),
                self._build_auth_banner(info, "success") or ft.Container(height=0),
                self.reset_email_field,
                send_btn,
                ft.TextButton("بازگشت به ورود", on_click=lambda e: self._show_login_screen()),
            ], spacing=14, width=380, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.page.controls.clear()
        self.page.add(self._auth_shell(content))
        self.page.update()

    def _handle_forgot_password_click(self, e):
        email = (self.reset_email_field.value or "").strip() if self.reset_email_field else ""
        if not email:
            self.show_forgot_password_screen(error="ایمیل را وارد کنید")
            return
        self._pending_reset_email = email
        if self.on_forgot_password:
            self.on_forgot_password(email)

    def show_reset_password_screen(self, email: str, error: Optional[str] = None, info: Optional[str] = None):
        self._auth_busy = False
        self._pending_reset_email = email
        self.reset_code_field = self._auth_text_field("کد ۶ رقمی بازیابی", ft.Icons.LOCK_ROUNDED)
        self.reset_password_field = self._auth_text_field("رمز عبور جدید", ft.Icons.LOCK_ROUNDED, password=True)
        reset_btn = ft.ElevatedButton(
            "تغییر رمز عبور",
            icon=ft.Icons.LOCK_ROUNDED,
            disabled=self._auth_busy,
            on_click=self._handle_reset_password_click,
            style=ft.ButtonStyle(bgcolor=self.primary_color, color=ft.Colors.WHITE),
        )
        content = ft.Column(
            controls=[
                ft.Text("تنظیم رمز عبور جدید", size=24, weight=ft.FontWeight.BOLD, color=self.text_primary),
                ft.Text(f"کد بازیابی برای {email} ارسال شده است.", size=13, color=self.text_secondary),
                self._build_auth_banner(error, "error") or ft.Container(height=0),
                self._build_auth_banner(info, "success") or ft.Container(height=0),
                self.reset_code_field,
                self.reset_password_field,
                reset_btn,
                ft.TextButton("بازگشت به ورود", on_click=lambda e: self._show_login_screen()),
            ], spacing=14, width=380, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.page.controls.clear()
        self.page.add(self._auth_shell(content))
        self.page.update()

    def _handle_reset_password_click(self, e):
        code = (self.reset_code_field.value or "").strip() if self.reset_code_field else ""
        password = self.reset_password_field.value or "" if self.reset_password_field else ""
        if not code or not password:
            self.show_reset_password_screen(self._pending_reset_email, error="کد و رمز عبور جدید را وارد کنید")
            return
        if self.on_reset_password:
            self.on_reset_password(self._pending_reset_email, code, password)

    # ---------------- Signup ----------------

    def _show_signup_screen(self, error: Optional[str] = None):
        self._auth_busy = False
        self.page.controls.clear()
        self.page.add(self._auth_shell(self._build_signup_form(error)))
        self.page.update()

    def show_signup_error(self, message: str):
        self._auth_busy = False
        self._show_signup_screen(error=message)

    def _build_signup_form(self, error: Optional[str] = None) -> ft.Column:
        self.signup_username_field = self._auth_text_field("نام شما", ft.Icons.PERSON_ROUNDED)
        self.signup_email_field = self._auth_text_field("ایمیل شما", ft.Icons.EMAIL_ROUNDED)
        self.signup_password_field = self._auth_text_field("رمز عبور (حداقل ۸ کاراکتر)", ft.Icons.LOCK_ROUNDED, password=True)
        self.signup_confirm_field = self._auth_text_field(
            "تکرار رمز عبور", ft.Icons.LOCK_ROUNDED, password=True, on_submit=self._handle_signup_click
        )

        signup_btn = ft.ElevatedButton(
            content=ft.Row(
                controls=(
                    [ft.ProgressRing(width=16, height=16, stroke_width=2, color=ft.Colors.WHITE)]
                    if self._auth_busy else []
                ) + [ft.Text("در حال ثبت‌نام..." if self._auth_busy else "ایجاد حساب کاربری", size=15, weight=ft.FontWeight.W_600)],
                spacing=10,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            style=ft.ButtonStyle(
                bgcolor=self.primary_color,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding.symmetric(horizontal=20, vertical=18),
                overlay_color=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                elevation=0,
            ),
            disabled=self._auth_busy,
            on_click=self._handle_signup_click,
        )

        return ft.Column(
            controls=[
                ft.Text("ساخت حساب کاربری", size=26, weight=ft.FontWeight.BOLD, color=self.text_primary),
                ft.Text("حساب خود را با ایمیل و رمز عبور بسازید؛ نیازی به تایید ایمیل نیست.", size=14, color=self.text_secondary),
                ft.Container(height=28),
                self._build_auth_banner(error, "error") or ft.Container(height=0),
                self._create_field_container("نام کاربری", self.signup_username_field),
                ft.Container(height=14),
                self._create_field_container("ایمیل", self.signup_email_field),
                ft.Container(height=14),
                self._create_field_container("رمز عبور", self.signup_password_field),
                ft.Container(height=14),
                self._create_field_container("تکرار رمز عبور", self.signup_confirm_field),
                ft.Container(height=26),
                signup_btn,
                ft.Container(height=22),
                ft.Row(
                    controls=[
                        ft.Text("قبلاً حساب کاربری ساخته‌اید؟", size=13, color=self.text_secondary),
                        ft.TextButton(
                            content=ft.Text("وارد شوید", size=13, weight=ft.FontWeight.W_600, color=self.primary_color),
                            on_click=lambda e: self._show_login_screen(),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=2,
                ),
            ],
            width=380,
        )

    def _handle_signup_click(self, e):
        if self._auth_busy:
            return
        username = (self.signup_username_field.value or "").strip() if self.signup_username_field else ""
        email = (self.signup_email_field.value or "").strip() if self.signup_email_field else ""
        password = self.signup_password_field.value or "" if self.signup_password_field else ""
        confirm = self.signup_confirm_field.value or "" if self.signup_confirm_field else ""
        self._auth_busy = True
        self._show_signup_screen()
        if self.on_signup:
            self.on_signup(email, username, password, confirm)

    # ---------------- Email verification ----------------

    def show_verify_screen(self, email: str, error: Optional[str] = None, info: Optional[str] = None):
        self._auth_busy = False
        self._pending_verify_email = email
        self.page.controls.clear()
        self.page.add(self._auth_shell(self._build_verify_form(email, error, info)))
        self.page.update()

    def _build_verify_form(self, email: str, error: Optional[str] = None, info: Optional[str] = None) -> ft.Column:
        self.verify_code_field = ft.TextField(
            hint_text="۶ رقم",
            border_color="#E5E7EB",
            focused_border_color=self.primary_color,
            border_radius=10,
            text_size=22,
            text_align=ft.TextAlign.CENTER,
            max_length=6,
            keyboard_type=ft.KeyboardType.NUMBER,
            input_filter=ft.InputFilter(regex_string=r"[0-9]", allow=True),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=16),
            on_submit=self._handle_verify_click,
        )

        verify_btn = ft.ElevatedButton(
            content=ft.Row(
                controls=(
                    [ft.ProgressRing(width=16, height=16, stroke_width=2, color=ft.Colors.WHITE)]
                    if self._auth_busy else []
                ) + [ft.Text("در حال بررسی..." if self._auth_busy else "تایید کد", size=15, weight=ft.FontWeight.W_600)],
                spacing=10,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            style=ft.ButtonStyle(
                bgcolor=self.primary_color,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding.symmetric(horizontal=20, vertical=18),
                overlay_color=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                elevation=0,
            ),
            disabled=self._auth_busy,
            on_click=self._handle_verify_click,
        )

        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Icon(ft.Icons.MARK_EMAIL_READ_ROUNDED, size=30, color=self.primary_color),
                    bgcolor=ft.Colors.with_opacity(0.1, self.primary_color),
                    border_radius=16,
                    padding=16,
                ),
                ft.Container(height=18),
                ft.Text("تایید ایمیل", size=24, weight=ft.FontWeight.BOLD, color=self.text_primary),
                ft.Text(
                    f"کد ۶ رقمی ارسال‌شده به {email} را وارد کنید",
                    size=13,
                    color=self.text_secondary,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=24),
                self._build_auth_banner(error, "error") or ft.Container(height=0),
                self._build_auth_banner(info, "success") or ft.Container(height=0),
                self.verify_code_field,
                ft.Container(height=22),
                verify_btn,
                ft.Container(height=18),
                ft.Row(
                    controls=[
                        ft.TextButton(
                            content=ft.Text("ارسال مجدد کد", size=13, weight=ft.FontWeight.W_600, color=self.primary_color),
                            on_click=lambda e: self.on_resend_code(email) if self.on_resend_code else None,
                        ),
                        ft.TextButton(
                            content=ft.Text("بازگشت به ورود", size=13, color=self.text_secondary),
                            on_click=lambda e: self._show_login_screen(),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            width=380,
        )

    def _handle_verify_click(self, e):
        if self._auth_busy:
            return
        code = (self.verify_code_field.value or "").strip() if self.verify_code_field else ""
        if not code:
            self.show_verify_screen(self._pending_verify_email, error="کد تایید را وارد کنید")
            return
        self._auth_busy = True
        self.show_verify_screen(self._pending_verify_email)
        if self.on_verify_email:
            self.on_verify_email(self._pending_verify_email, code)

    # ---------------- Profile / logout ----------------

    def _open_profile_menu(self, e):
        """Small account dialog opened from the header avatar — shows
        who's signed in and offers logout."""
        username = (self.current_user or {}).get("username") or "کاربر"
        email = (self.current_user or {}).get("email") or ""

        dialog = ft.AlertDialog(
            modal=True,
            shape=ft.RoundedRectangleBorder(radius=16),
            title=ft.Row(
                controls=[
                    ft.CircleAvatar(
                        content=ft.Icon(ft.Icons.PERSON_ROUNDED, size=20),
                        color=ft.Colors.WHITE,
                        bgcolor=self.accent_color,
                        radius=20,
                    ),
                    ft.Column(
                        controls=[
                            ft.Text(username, size=15, weight=ft.FontWeight.W_600, color=self.text_primary),
                            ft.Text(email, size=12, color=ft.Colors.GREY_500),
                        ],
                        spacing=2,
                    ),
                ],
                spacing=12,
            ),
            actions=[
                ft.TextButton("بستن", on_click=lambda ev: self._close_dialog(dialog)),
                ft.ElevatedButton(
                    content=ft.Row(
                        controls=[ft.Icon(ft.Icons.LOGOUT_ROUNDED, size=16), ft.Text("خروج از حساب", size=13)],
                        spacing=6,
                    ),
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.RED_600),
                        color=ft.Colors.RED_600,
                        shape=ft.RoundedRectangleBorder(radius=8),
                        elevation=0,
                    ),
                    on_click=lambda ev: self._handle_logout_click(dialog),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        self._open_dialog(dialog)

    def _open_dialog(self, dialog: ft.AlertDialog):
        """Shows a dialog. show_dialog()/pop_dialog() is the current Flet
        API (confirmed against the official docs — page.open()/page.close()
        was renamed away as part of Flet's ongoing rewrite, which is why
        page.open() can be missing entirely on some installs). Falls back
        to the older page.open()/page.close() and, failing that, the
        classic overlay.append()+dialog.open=True pattern, so this keeps
        working even if the target Flet version shifts again."""
        if hasattr(self.page, "show_dialog"):
            self.page.show_dialog(dialog)
        elif hasattr(self.page, "open"):
            self.page.open(dialog)
        else:
            if dialog not in self.page.overlay:
                self.page.overlay.append(dialog)
            dialog.open = True
            self.page.update()

    def _close_dialog(self, dialog: ft.AlertDialog):
        if hasattr(self.page, "pop_dialog"):
            self.page.pop_dialog()
        elif hasattr(self.page, "close"):
            self.page.close(dialog)
        else:
            dialog.open = False
            self.page.update()

    def _handle_logout_click(self, dialog: ft.AlertDialog):
        self._close_dialog(dialog)
        if self.on_logout:
            self.on_logout()

    # ========== BUILD METHODS ==========

    def _build_splash_screen(self) -> ft.Container:
        """Build splash screen"""
        return ft.Container(
            content=ft.Column(
                controls=[
                    # App icon
                    ft.Container(
                        content=ft.Icon(
                            ft.Icons.MENU_BOOK_ROUNDED,
                            size=80,
                            color=ft.Colors.WHITE,
                        ),
                        bgcolor=self.primary_color,
                        border_radius=20,
                        padding=30,
                        shadow=ft.BoxShadow(
                            spread_radius=2,
                            blur_radius=15,
                            color=ft.Colors.with_opacity(0.3, self.primary_color),
                        ),
                    ),
                    ft.Container(height=30),
                    # App name
                    ft.Text(
                        "مدیریت کتاب",
                        size=36,
                        weight=ft.FontWeight.BOLD,
                        color=self.primary_color,
                    ),
                    ft.Container(height=10),
                    # Subtitle
                    ft.Text(
                        "نرم‌افزار مدیریت کتابخانه شخصی",
                        size=16,
                        color=self.text_secondary,
                    ),
                    ft.Container(height=40),
                    # Loading indicator
                    ft.ProgressBar(
                        width=200,
                        color=self.primary_color,
                        bgcolor=ft.Colors.GREY_200,
                    ),
                    ft.Container(height=15),
                    ft.Text(
                        "در حال بارگذاری...",
                        size=13,
                        color=ft.Colors.GREY_500,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=self.surface_color,
            expand=True,
            alignment=ft.Alignment.CENTER,
        )

    def _build_sidebar(self) -> ft.Container:
        """Build sidebar navigation"""
        return ft.Container(
            content=ft.Column(
                controls=[
                    # Logo
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Container(
                                    content=ft.Icon(ft.Icons.MENU_BOOK_ROUNDED, size=22, color=ft.Colors.WHITE),
                                    bgcolor=self.primary_color,
                                    border_radius=10,
                                    padding=8,
                                ),
                                ft.Text("کتاب‌خانه", size=19, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ],
                            spacing=12,
                        ),
                        padding=ft.Padding.only(left=22, right=22, top=28, bottom=28),
                    ),
                    # Navigation buttons
                    ft.Column(
                        controls=[
                            self._create_sidebar_button(
                                ft.Icons.DASHBOARD_ROUNDED, "داشبورد", selected=True, key="dashboard",
                                on_click=lambda e: self.on_show_dashboard(e) if self.on_show_dashboard else None,
                            ),
                            self._create_sidebar_button(
                                ft.Icons.BOOK_ROUNDED, "کتاب‌ها", key="books",
                                on_click=lambda e: self.on_show_books(e) if self.on_show_books else None,
                            ),
                            self._create_sidebar_button(
                                ft.Icons.ANALYTICS_ROUNDED, "گزارشات", key="reports",
                                on_click=lambda e: self.on_show_reports(e) if self.on_show_reports else None,
                            ),
                            self._create_sidebar_button(
                                ft.Icons.AUTO_AWESOME_ROUNDED,
                                "دستیار کتابخانه", key="assistant",
                                on_click=lambda e: self.on_show_assistant(e) if self.on_show_assistant else None,
                            ),
                            self._create_sidebar_button(
                                ft.Icons.DOWNLOAD_ROUNDED,
                                "خروجی Excel",
                                on_click=lambda e: self.on_export_excel(e) if self.on_export_excel else None,
                            ),
                            self._create_sidebar_button(
                                ft.Icons.SETTINGS_ROUNDED,
                                "تنظیمات", key="settings",
                                on_click=lambda e: self.on_show_settings(e) if self.on_show_settings else None,
                            ),
                            self._create_sidebar_button(
                                ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED,
                                "بروزرسانی",
                                on_click=lambda e: self._show_update_dialog(),
                            ),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                    # Version info
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Divider(color=ft.Colors.with_opacity(0.1, ft.Colors.WHITE)),
                                ft.GestureDetector(
                                    mouse_cursor=self.click_cursor,
                                    on_tap=lambda e: self._show_update_dialog(),
                                    content=ft.Text(
                                        f"نسخه {self.app_version}",
                                        size=12,
                                        color=ft.Colors.with_opacity(0.5, ft.Colors.WHITE),
                                        tooltip="برای بررسی بروزرسانی کلیک کنید",
                                    ),
                                ),
                            ],
                            spacing=10,
                        ),
                        padding=20,
                    ),
                ],
            ),
            width=250,
            bgcolor=self.sidebar_bg,
            padding=ft.Padding.symmetric(horizontal=14),
        )

    def _build_header(self) -> ft.Container:
        """Build top header bar"""
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Container(
                                content=ft.Icon(ft.Icons.LIBRARY_BOOKS_ROUNDED, size=22, color=ft.Colors.WHITE),
                                bgcolor=self.primary_color,
                                border_radius=10,
                                padding=8,
                            ),
                            ft.Text("مدیریت کتاب", size=22, weight=ft.FontWeight.BOLD, color=self.text_primary),
                        ],
                        spacing=12,
                    ),
                    ft.GestureDetector(
                        mouse_cursor=self.click_cursor,
                        on_tap=self._open_profile_menu,
                        content=ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Column(
                                    controls=[
                                        ft.Text(
                                            (self.current_user or {}).get("username")
                                            or (self.current_user or {}).get("email")
                                            or "کاربر",
                                            size=13,
                                            weight=ft.FontWeight.W_600,
                                            color=self.text_primary,
                                        ),
                                        ft.Text("مشاهده حساب", size=11, color=ft.Colors.GREY_500),
                                    ],
                                    spacing=0,
                                    horizontal_alignment=ft.CrossAxisAlignment.END,
                                ),
                                ft.CircleAvatar(
                                    content=ft.Icon(ft.Icons.PERSON_ROUNDED, size=20),
                                    color=ft.Colors.WHITE,
                                    bgcolor=self.accent_color,
                                    radius=20,
                                ),
                            ],
                            spacing=10,
                        ),
                        padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                        border_radius=30,
                        ink=True,
                        tooltip="حساب کاربری",
                        ),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            padding=ft.Padding.only(left=30, right=30, top=18, bottom=18),
            bgcolor=self.surface_color,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=8,
                offset=ft.Offset(0, 2),
                color=ft.Colors.with_opacity(0.04, ft.Colors.BLACK),
            ),
        )

    def _greeting_text(self) -> str:
        """Time-of-day greeting personalized with the user's name."""
        from datetime import datetime
        hour = datetime.now().hour
        if 5 <= hour < 12:
            part = "صبح بخیر"
        elif 12 <= hour < 17:
            part = "ظهر بخیر"
        elif 17 <= hour < 21:
            part = "عصر بخیر"
        else:
            part = "شب بخیر"
        name = (self.current_user or {}).get("username") or (self.current_user or {}).get("email", "").split("@")[0]
        return f"{part}{', ' + name if name else ''} 👋"

    @classmethod
    def _shamsi_today(cls):
        """Today's date as a Shamsi (year, month, day) tuple — converts
        the system clock once (see _gregorian_to_jalali) and nothing
        else touches Gregorian from here."""
        from datetime import datetime
        now = datetime.now()
        return cls._gregorian_to_jalali(now.year, now.month, now.day)

    @classmethod
    def _days_since_shamsi(cls, date_str: Optional[str]) -> Optional[int]:
        """How many days ago a stored Shamsi date was, relative to today
        — entirely in Shamsi terms via _shamsi_to_ordinal (today's
        Gregorian clock reading is converted to Shamsi once via
        _shamsi_today, then everything is ordinal subtraction). Returns
        None if the date is empty/unparseable."""
        ymd = cls._shamsi_ymd(date_str)
        if not ymd:
            return None
        today_jy, today_jm, today_jd = cls._shamsi_today()
        return cls._shamsi_to_ordinal(today_jy, today_jm, today_jd) - cls._shamsi_to_ordinal(*ymd)

    def _weekly_progress_text(self) -> str:
        """One-line 'books finished this week' stat, shown under the
        dashboard greeting."""
        count = 0
        for b in self._all_books:
            if b.get("status") != "خوانده شده":
                continue
            days_ago = self._days_since_shamsi(b.get("end_date"))
            if days_ago is not None and 0 <= days_ago <= 7:
                count += 1
        if count == 0:
            return "این هفته هنوز کتابی تموم نکردی — یکی رو شروع کن! 📖"
        if count == 1:
            return "این هفته 1 کتاب تموم کردی 🎉"
        return f"این هفته {count} کتاب تموم کردی 🎉"

    def _build_main_content(self) -> ft.Container:
        """Build main content area"""
        self._weekly_stat_text = ft.Text(self._weekly_progress_text(), size=13, color=ft.Colors.GREY_500)
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(self._greeting_text(), size=15, color=self.text_secondary),
                    self._weekly_stat_text,
                    ft.Container(height=10),
                    self._build_dashboard_cards(),
                    ft.Container(height=20),
                    self._build_search_area(),
                    self._build_filters_panel(),
                    ft.Container(height=20),
                    self._build_table_section(),
                    ft.Container(height=20),
                    self._build_form_section(),
                ],
                scroll=ft.ScrollMode.AUTO,
                expand=True,
            ),
            padding=30,
            expand=True,
            bgcolor=self.page_bg,
        )

    def _build_dashboard_cards(self) -> ft.Row:
        """Build statistics dashboard cards"""
        card_data = [
            ("کل کتاب‌ها", ft.Icons.BOOK_ROUNDED, self.card_colors[0], "total"),
            ("خوانده شده", ft.Icons.CHECK_CIRCLE_ROUNDED, self.card_colors[1], "read"),
            ("در حال مطالعه", ft.Icons.AUTO_STORIES_ROUNDED, self.card_colors[2], "reading"),
            ("نخوانده", ft.Icons.BOOKMARK_BORDER_ROUNDED, self.card_colors[3], "unread"),
            ("مجموع صفحات", ft.Icons.LAYERS_ROUNDED, self.card_colors[4], "pages"),
        ]

        cards = []
        for title, icon, color, key in card_data:
            value_text = ft.Text(
                "--",
                size=26,
                weight=ft.FontWeight.BOLD,
                color=self.text_primary,
            )
            self.stat_labels[key] = value_text

            card = ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Container(width=4, bgcolor=color, border_radius=4, height=64),
                        ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Icon(icon, size=20, color=color),
                                    bgcolor=ft.Colors.with_opacity(0.12, color),
                                    border_radius=10,
                                    padding=8,
                                ),
                                ft.Text(title, size=13, color=self.text_secondary, weight=ft.FontWeight.W_500),
                                value_text,
                            ],
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.START,
                        ),
                    ],
                    spacing=14,
                ),
                bgcolor=self.surface_color,
                border_radius=14,
                padding=ft.Padding.only(left=16, right=12, top=16, bottom=16),
                shadow=ft.BoxShadow(
                    spread_radius=0,
                    blur_radius=12,
                    offset=ft.Offset(0, 3),
                    color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
                ),
                expand=True,
            )
            cards.append(card)

        return ft.Row(controls=cards, spacing=15, expand=True)

    def _build_search_area(self) -> ft.Row:
        """Build search bar with buttons"""
        self.search_field = ft.TextField(
            hint_text="جستجو بر اساس عنوان، نویسنده یا موضوع...",
            prefix_icon=ft.Icon(ft.Icons.SEARCH_ROUNDED),
            border_color="#E5E7EB",
            focused_border_color=self.primary_color,
            border_radius=12,
            bgcolor=self.surface_color,
            content_padding=ft.Padding.symmetric(horizontal=16, vertical=14),
            expand=True,
            on_change=lambda e: self.on_search_books(e.control.value) if self.on_search_books else None,
            on_submit=lambda e: self.on_search_books(e.control.value) if self.on_search_books else None,
        )

        search_button = ft.ElevatedButton(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.SEARCH, size=18),
                    ft.Text("جستجو", size=14),
                ],
                spacing=5,
            ),
            style=ft.ButtonStyle(
                bgcolor=self.primary_color,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(horizontal=20, vertical=17),
                elevation=0,
            ),
            on_click=lambda e: self.on_search_books(self.search_field.value) if self.on_search_books and self.search_field else None,
        )

        refresh_button = ft.OutlinedButton(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.REFRESH_ROUNDED, size=18),
                    ft.Text("بروزرسانی", size=14),
                ],
                spacing=5,
            ),
            style=ft.ButtonStyle(
                color="#374151",
                side=ft.BorderSide(1, "#E5E7EB"),
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(horizontal=20, vertical=17),
            ),
            on_click=lambda e: self.on_refresh_table() if self.on_refresh_table else None,
        )

        filters_button = ft.OutlinedButton(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.TUNE_ROUNDED, size=18),
                    ft.Text("فیلترهای پیشرفته", size=14),
                ],
                spacing=5,
            ),
            style=ft.ButtonStyle(
                color=self.primary_color,
                side=ft.BorderSide(1, self.primary_color),
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(horizontal=20, vertical=17),
            ),
            on_click=self._toggle_filters_panel,
        )

        duplicates_button = ft.OutlinedButton(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.CONTENT_COPY_ROUNDED, size=18),
                    ft.Text("موارد تکراری", size=14),
                ],
                spacing=5,
            ),
            style=ft.ButtonStyle(
                color="#374151",
                side=ft.BorderSide(1, "#E5E7EB"),
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(horizontal=20, vertical=17),
            ),
            on_click=lambda e: self._show_duplicates_dialog(),
        )

        self.results_count_text = ft.Text("", size=12, color=ft.Colors.GREY_500)

        return ft.Column(
            controls=[
                ft.Row(
                    controls=[self.search_field, search_button, filters_button, duplicates_button, refresh_button],
                    spacing=10,
                ),
                ft.Container(
                    content=self.results_count_text,
                    padding=ft.Padding.only(top=6, right=4),
                ),
            ],
            spacing=0,
        )

    # ---------------- Smart search + advanced filtering ----------------

    def _toggle_filters_panel(self, e=None):
        self._filters_expanded = not getattr(self, "_filters_expanded", False)
        if self.filters_panel_container is not None:
            self.filters_panel_container.visible = self._filters_expanded
            if self._filters_expanded and not self._facets_loaded:
                self._refresh_facet_options()
            self.page.update()

    def _refresh_facet_options(self):
        """Populate the status/category dropdown options from whatever
        values currently exist in the library, so filters always match
        real data instead of a hardcoded list."""
        facets = {}
        if self.on_get_facets:
            try:
                facets = self.on_get_facets() or {}
            except Exception:
                facets = {}
        statuses = facets.get("statuses") or []
        categories = facets.get("categories") or []

        if self.filter_status_dropdown is not None:
            self.filter_status_dropdown.options = [ft.DropdownOption(key="", text="همه وضعیت‌ها")] + [
                ft.DropdownOption(key=s, text=s) for s in statuses
            ]
        if self.filter_category_dropdown is not None:
            self.filter_category_dropdown.options = [ft.DropdownOption(key="", text="همه موضوعات")] + [
                ft.DropdownOption(key=c, text=c) for c in categories
            ]
        self._facets_loaded = True

    def _build_filters_panel(self) -> ft.Container:
        self.filter_status_dropdown = ft.Dropdown(
            label="وضعیت",
            options=[ft.DropdownOption(key="", text="همه وضعیت‌ها")],
            value="",
            border_radius=10,
            expand=True,
        )
        self.filter_category_dropdown = ft.Dropdown(
            label="موضوع",
            options=[ft.DropdownOption(key="", text="همه موضوعات")],
            value="",
            border_radius=10,
            expand=True,
        )
        self.filter_min_rating_dropdown = ft.Dropdown(
            label="حداقل امتیاز",
            options=[ft.DropdownOption(key="", text="بدون حداقل")] + [
                ft.DropdownOption(key=str(r), text=f"{r}+") for r in [1, 2, 3, 4, 5]
            ],
            value="",
            border_radius=10,
            expand=True,
        )
        self.filter_sort_dropdown = ft.Dropdown(
            label="مرتب‌سازی بر اساس",
            options=[
                ft.DropdownOption(key="id", text="پیش‌فرض"),
                ft.DropdownOption(key="title", text="عنوان"),
                ft.DropdownOption(key="author", text="نویسنده"),
                ft.DropdownOption(key="pages", text="تعداد صفحات"),
                ft.DropdownOption(key="rating", text="امتیاز"),
                ft.DropdownOption(key="progress", text="پیشرفت"),
                ft.DropdownOption(key="end_date", text="تاریخ پایان"),
            ],
            value="id",
            border_radius=10,
            expand=True,
        )
        self._sort_desc = getattr(self, "_sort_desc", False)
        self.filter_sort_dir_button = ft.IconButton(
            icon=ft.Icons.ARROW_DOWNWARD_ROUNDED if not self._sort_desc else ft.Icons.ARROW_UPWARD_ROUNDED,
            tooltip="تغییر جهت مرتب‌سازی",
            on_click=self._toggle_sort_direction,
        )

        apply_button = ft.ElevatedButton(
            "اعمال فیلتر",
            icon=ft.Icons.CHECK_ROUNDED,
            style=ft.ButtonStyle(
                bgcolor=self.primary_color,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
            on_click=lambda e: self._apply_filters(),
        )
        clear_button = ft.TextButton(
            "پاک کردن فیلترها",
            icon=ft.Icons.CLEAR_ROUNDED,
            on_click=lambda e: self._clear_filters(),
        )

        self.filters_panel_container = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            self.filter_status_dropdown,
                            self.filter_category_dropdown,
                            self.filter_min_rating_dropdown,
                        ],
                        spacing=10,
                    ),
                    ft.Row(
                        controls=[
                            self.filter_sort_dropdown,
                            self.filter_sort_dir_button,
                            ft.Container(expand=True),
                            clear_button,
                            apply_button,
                        ],
                        spacing=10,
                        alignment=ft.MainAxisAlignment.START,
                    ),
                ],
                spacing=12,
            ),
            bgcolor=self.surface_color,
            border_radius=12,
            padding=16,
            margin=ft.Margin.only(top=10),
            border=ft.Border.all(1, "#EEF0F5"),
            visible=getattr(self, "_filters_expanded", False),
        )
        return self.filters_panel_container

    def _toggle_sort_direction(self, e=None):
        self._sort_desc = not getattr(self, "_sort_desc", False)
        self.filter_sort_dir_button.icon = (
            ft.Icons.ARROW_UPWARD_ROUNDED if self._sort_desc else ft.Icons.ARROW_DOWNWARD_ROUNDED
        )
        self.page.update()

    def _apply_filters(self):
        if not self.on_filter_books:
            return
        self._filters_active = True
        filters = {
            "query": (self.search_field.value or "").strip() if self.search_field else "",
            "status": [self.filter_status_dropdown.value] if self.filter_status_dropdown and self.filter_status_dropdown.value else None,
            "category": [self.filter_category_dropdown.value] if self.filter_category_dropdown and self.filter_category_dropdown.value else None,
            "min_rating": float(self.filter_min_rating_dropdown.value) if self.filter_min_rating_dropdown and self.filter_min_rating_dropdown.value else None,
            "sort_by": self.filter_sort_dropdown.value if self.filter_sort_dropdown else "id",
            "sort_desc": getattr(self, "_sort_desc", False),
        }
        self.on_filter_books(filters)

    def _clear_filters(self):
        self._filters_active = False
        if self.filter_status_dropdown:
            self.filter_status_dropdown.value = ""
        if self.filter_category_dropdown:
            self.filter_category_dropdown.value = ""
        if self.filter_min_rating_dropdown:
            self.filter_min_rating_dropdown.value = ""
        if self.filter_sort_dropdown:
            self.filter_sort_dropdown.value = "id"
        self._sort_desc = False
        if self.search_field:
            self.search_field.value = ""
        self.page.update()
        if self.on_refresh_table:
            self.on_refresh_table()

    def _show_duplicates_dialog(self):
        groups = []
        if self.on_find_duplicates:
            try:
                groups = self.on_find_duplicates() or []
            except Exception:
                groups = []

        if not groups:
            body = ft.Container(
                content=ft.Text("هیچ کتاب تکراری‌ای پیدا نشد 🎉", size=14, color=self.text_secondary),
                padding=20,
            )
        else:
            rows = []
            for group in groups:
                rows.append(
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text(
                                    f"{group[0].get('title')} — {group[0].get('author')}",
                                    size=14,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Column(
                                    controls=[
                                        ft.Row(
                                            controls=[
                                                ft.Text(f"شناسه {b['id']} · صفحات {b.get('pages') or 0} · وضعیت {b.get('status') or '-'}", size=12, color=self.text_secondary),
                                                ft.TextButton(
                                                    "حذف این مورد",
                                                    icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                                    style=ft.ButtonStyle(color=ft.Colors.RED_400),
                                                    on_click=lambda e, bid=b["id"]: self._handle_delete_duplicate(bid),
                                                ),
                                            ],
                                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        )
                                        for b in group
                                    ],
                                    spacing=4,
                                ),
                            ],
                            spacing=6,
                        ),
                        padding=12,
                        border=ft.Border.all(1, "#EEF0F5"),
                        border_radius=10,
                        margin=ft.Margin.only(bottom=8),
                    )
                )
            body = ft.Container(
                content=ft.Column(controls=rows, scroll=ft.ScrollMode.AUTO, spacing=0),
                width=480,
                height=400,
            )

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("کتاب‌های تکراری", weight=ft.FontWeight.BOLD),
            content=body,
            actions=[ft.TextButton("بستن", on_click=lambda e: self._close_dialog(dialog))],
        )
        self._open_dialog(dialog)

    def _handle_delete_duplicate(self, book_id: int):
        if self.on_delete_book:
            self.on_delete_book(book_id)
        self.show_success("کتاب تکراری حذف شد")
        # Refresh the duplicates list in place.
        self._show_duplicates_dialog()

    # ---------------- Auto-update ----------------

    def _show_update_dialog(self):
        status_text = ft.Text(f"نسخه فعلی: {self.app_version}", size=14, color=ft.Colors.GREY_700)
        changelog_text = ft.Text("", size=13, color=self.text_secondary, selectable=True)
        progress_bar = ft.ProgressBar(value=0, visible=False, color=self.primary_color)
        progress_label = ft.Text("", size=12, color=ft.Colors.GREY_500, visible=False)

        check_button = ft.ElevatedButton(
            "بررسی بروزرسانی",
            icon=ft.Icons.REFRESH_ROUNDED,
            style=ft.ButtonStyle(bgcolor=self.primary_color, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=10)),
        )
        install_button = ft.ElevatedButton(
            "دانلود و نصب",
            icon=ft.Icons.DOWNLOAD_ROUNDED,
            visible=False,
            style=ft.ButtonStyle(bgcolor=self.accent_color, color=ft.Colors.WHITE, shape=ft.RoundedRectangleBorder(radius=10)),
        )

        history_column = ft.Column(controls=[], spacing=8)
        self._load_update_history(history_column)

        state = {"manifest": None}

        def do_check(e=None):
            check_button.disabled = True
            check_button.text = "در حال بررسی..."
            self.page.update()
            manifest = self.on_check_update() if self.on_check_update else None
            check_button.disabled = False
            check_button.text = "بررسی بروزرسانی"
            if manifest:
                state["manifest"] = manifest
                status_text.value = f"نسخه جدید موجود است: {manifest.version} (نسخه فعلی: {self.app_version})"
                status_text.color = self.accent_color
                changelog_text.value = manifest.changelog or ""
                install_button.visible = True
            else:
                status_text.value = f"نسخه فعلی: {self.app_version} — شما از آخرین نسخه استفاده می‌کنید ✅"
                status_text.color = ft.Colors.GREY_700
                changelog_text.value = ""
                install_button.visible = False
            self.page.update()

        def on_progress(fraction: float):
            progress_bar.value = fraction
            progress_label.value = f"در حال دانلود... {int(fraction * 100)}%"
            self.page.update()

        def do_install(e=None):
            manifest = state.get("manifest")
            if not manifest or not self.on_download_update or not self.on_install_update:
                return
            install_button.disabled = True
            progress_bar.visible = True
            progress_label.visible = True
            progress_label.value = "در حال دانلود..."
            self.page.update()

            path = self.on_download_update(manifest, on_progress)
            if not path:
                install_button.disabled = False
                progress_bar.visible = False
                progress_label.visible = False
                self.page.update()
                return

            progress_label.value = "در حال نصب..."
            self.page.update()
            self.on_install_update(manifest)

        check_button.on_click = do_check
        install_button.on_click = do_install

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("بروزرسانی برنامه", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        status_text,
                        changelog_text,
                        ft.Row(controls=[check_button, install_button], spacing=10),
                        progress_bar,
                        progress_label,
                        ft.Divider(),
                        ft.Text("تاریخچه نسخه‌ها", size=14, weight=ft.FontWeight.BOLD),
                        history_column,
                    ],
                    spacing=10,
                    scroll=ft.ScrollMode.AUTO,
                    tight=True,
                ),
                width=460,
                height=420,
            ),
            actions=[ft.TextButton("بستن", on_click=lambda e: self._close_dialog(dialog))],
        )
        self._open_dialog(dialog)

    def _load_update_history(self, history_column: ft.Column):
        history = self.on_get_update_history() if self.on_get_update_history else []
        cached = set(self.on_get_cached_versions() if self.on_get_cached_versions else [])

        if not history:
            history_column.controls = [ft.Text("تاریخچه‌ای موجود نیست", size=12, color=ft.Colors.GREY_500)]
            return

        rows = []
        for manifest in history[:10]:
            is_current = manifest.version == self.app_version
            can_rollback = manifest.version in cached and not is_current
            rows.append(
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text(
                                    f"نسخه {manifest.version}" + (" (فعلی)" if is_current else ""),
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                ),
                                ft.Text(manifest.released_at[:10] if manifest.released_at else "", size=11, color=ft.Colors.GREY_500),
                            ],
                            spacing=2,
                        ),
                        ft.TextButton(
                            "بازگردانی",
                            disabled=not can_rollback,
                            on_click=lambda e, v=manifest.version: self.on_rollback_update(v) if self.on_rollback_update else None,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )
        history_column.controls = rows

    def _build_table_section(self) -> ft.Container:
        """Build books table section"""
        self.books_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("جلد", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("شناسه", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("عنوان", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("نویسنده", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("صفحات", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("وضعیت", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("امتیاز", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("پیشرفت", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("موضوع", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("مترجم", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("انتشارات", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("تاریخ انتشار", weight=ft.FontWeight.BOLD, size=13)),
                ft.DataColumn(ft.Text("نوبت چاپ", weight=ft.FontWeight.BOLD, size=13)),
            ],
            rows=[],
            border=ft.Border.all(1, "#EEF0F5"),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, "#EEF0F5"),
            horizontal_lines=ft.BorderSide(1, "#EEF0F5"),
            heading_row_color=ft.Colors.with_opacity(0.04, self.primary_color),
            heading_row_height=48,
            data_row_min_height=46,
            column_spacing=20,
            show_checkbox_column=True,
            expand=True,
        )

        self.table_empty_state = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(ft.Icons.SEARCH_OFF_ROUNDED, size=40, color=self.border_subtle),
                    ft.Text("کتابی یافت نشد", size=14, color=ft.Colors.GREY_500),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
            ),
            padding=40,
            alignment=ft.Alignment.CENTER,
            visible=False,
        )
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Container(width=4, height=20, bgcolor=self.primary_color, border_radius=4),
                                    ft.Text("لیست کتاب‌ها", size=17, weight=ft.FontWeight.BOLD, color=self.text_primary),
                                ],
                                spacing=10,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self.table_empty_state,
                    ft.Container(
                        content=ft.Row(
                            controls=[self.books_table],
                            scroll=ft.ScrollMode.AUTO,
                        ),
                        margin=ft.Margin.only(top=15),
                    ),
                ],
            ),
            padding=25,
            border_radius=14,
            bgcolor=self.surface_color,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=12,
                offset=ft.Offset(0, 3),
                color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
            ),
        )

    def _build_form_section(self) -> ft.Container:
        """Build book entry form"""
        # Initialize form fields
        self.title_field = ft.TextField(
            hint_text="عنوان کتاب را وارد کنید",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.author_field = ft.TextField(
            hint_text="نام نویسنده را وارد کنید",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.pages_field = ft.TextField(
            hint_text="تعداد صفحات را وارد کنید",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
            keyboard_type=ft.KeyboardType.NUMBER,
            input_filter=ft.InputFilter(regex_string=r"[0-9]", allow=True),
            on_change=self._only_numbers,
        )

        self.status_dropdown = ft.Dropdown(
            hint_text="انتخاب وضعیت",
            value=(self.preferences or {}).get("default_status") or None,
            options=[
                ft.DropdownOption(key="در حال مطالعه", text="در حال مطالعه"),
                ft.DropdownOption(key="خوانده شده", text="خوانده شده"),
                ft.DropdownOption(key="نخوانده", text="نخوانده"),
            ],
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
            on_select=self._on_status_change,
        )

        self.rating_field = ft.TextField(
            hint_text="امتیاز از 5 (1 تا 5)",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
            keyboard_type=ft.KeyboardType.NUMBER,
            max_length=1,
            input_filter=ft.InputFilter(regex_string=r"[1-5]", allow=True),
        )

        self.category_field = ft.TextField(
            hint_text="موضوع کتاب را وارد کنید",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.translator_field = ft.TextField(
            hint_text="نام مترجم را وارد کنید (اختیاری)",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.publisher_field = ft.TextField(
            hint_text="نام انتشارات را وارد کنید",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.publish_date_field = ft.TextField(
            hint_text="مثلاً 1402",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.print_edition_field = ft.TextField(
            hint_text="مثلاً چاپ سوم",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.progress_label = ft.Text("0%", size=13, color=self.primary_color)
        self.progress_slider = ft.Slider(
            min=0,
            max=100,
            value=0,
            active_color=self.primary_color,
                on_change=self._on_progress_change,
        )




        self.start_date_field = ft.TextField(
            hint_text="1402/01/01",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.end_date_field = ft.TextField(
            hint_text="1402/01/01",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.notes_field = ft.TextField(
            hint_text="یادداشت خود را وارد کنید",
            multiline=True,
            min_lines=3,
            max_lines=5,
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=14,
        )

        self.public_checkbox = ft.Checkbox(
            label="انتشار عمومی این کتاب (دیگران می‌توانند آن را پیدا و به کتابخانه خود اضافه کنند)",
            value=False,
        )

        # Form buttons
        form_buttons = ft.Row(
            controls=[
                ft.ElevatedButton(
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.ADD_ROUNDED, size=18),
                            ft.Text("افزودن کتاب", size=14),
                        ],
                        spacing=5,
                    ),
                    style=ft.ButtonStyle(
                        bgcolor=self.primary_color,
                        color=ft.Colors.WHITE,
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding.symmetric(horizontal=25, vertical=15),
                    ),
                    on_click=self._handle_add_book,
                ),
                ft.OutlinedButton(
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.EDIT_ROUNDED, size=18),
                            ft.Text("ویرایش", size=14),
                        ],
                        spacing=5,
                    ),
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding.symmetric(horizontal=25, vertical=15),
                    ),
                    on_click=self._handle_edit_book,
                ),
                ft.OutlinedButton(
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.DELETE_ROUNDED, size=18),
                            ft.Text("حذف", size=14),
                        ],
                        spacing=5,
                    ),
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding.symmetric(horizontal=25, vertical=15),
                        color=ft.Colors.RED_400,
                    ),
                    on_click=self._handle_delete_book,
                ),
                ft.TextButton(
                    content=ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.CLEAR_ROUNDED, size=18),
                            ft.Text("پاک کردن فرم", size=14),
                        ],
                        spacing=5,
                    ),
                    style=ft.ButtonStyle(
                        padding=ft.Padding.symmetric(horizontal=25, vertical=15),
                    ),
                    on_click=self._handle_clear_form,
                ),
            ],
            spacing=10,
        )

        # Build form layout
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Container(width=4, height=20, bgcolor=self.accent_color, border_radius=4),
                            ft.Text("فرم اطلاعات کتاب", size=17, weight=ft.FontWeight.BOLD, color=self.text_primary),
                        ],
                        spacing=10,
                    ),
                    ft.Divider(height=20, color="#EEF0F5"),

                    # Cover picker + Row 1: Title, Author, Pages
                    ft.Row(
                        controls=[
                            self._build_cover_picker(),
                            ft.Row(
                                controls=[
                                    self._create_field_container("عنوان کتاب", self.title_field),
                                    self._create_field_container("نویسنده", self.author_field),
                                    self._create_field_container("تعداد صفحات", self.pages_field),
                                ],
                                spacing=15,
                                expand=True,
                            ),
                        ],
                        spacing=20,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),

                    # Row 2: Status, Rating, Category
                    ft.Row(
                        controls=[
                            self._create_field_container("وضعیت", self.status_dropdown),
                            self._create_field_container("امتیاز", self.rating_field),
                            self._create_field_container("موضوع", self.category_field),
                        ],
                        spacing=15,
                    ),

                    # Row 2b: Translator, Publisher, Publish Date, Print Edition
                    ft.Row(
                        controls=[
                            self._create_field_container("مترجم", self.translator_field),
                            self._create_field_container("انتشارات", self.publisher_field),
                            self._create_field_container("تاریخ انتشار", self.publish_date_field),
                            self._create_field_container("نوبت چاپ", self.print_edition_field),
                        ],
                        spacing=15,
                    ),

                    # Row 3: Progress, Start Date, End Date
                    ft.Row(
                        controls=[
                            self._create_progress_container(),
                            self._make_start_date_container(),
                            self._make_end_date_container(),
                        ],
                        spacing=15,
                    ),

                    ft.Container(height=10),

                    # Notes
                    self._create_field_container("یادداشت", self.notes_field),
                    self.public_checkbox,

                    ft.Divider(height=20, color="#EEF0F5"),
                    form_buttons,
                ],
                spacing=15,
            ),
            padding=25,
            border_radius=14,
            bgcolor=self.surface_color,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=12,
                offset=ft.Offset(0, 3),
                color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
            ),
        )

    # ========== HELPER METHODS ==========

    def _create_sidebar_button(self, icon, text: str, selected: bool = False, on_click=None, key: str = "") -> ft.GestureDetector:
        """Create a sidebar navigation button"""
        icon_control = ft.Icon(icon, size=19, color=ft.Colors.WHITE if selected else ft.Colors.with_opacity(0.65, ft.Colors.WHITE))
        text_control = ft.Text(
            text,
            size=14,
            color=ft.Colors.WHITE if selected else ft.Colors.with_opacity(0.75, ft.Colors.WHITE),
            weight=ft.FontWeight.W_600 if selected else ft.FontWeight.W_400,
        )
        container = ft.Container(
            content=ft.Row(controls=[icon_control, text_control], spacing=14),
            padding=ft.Padding.symmetric(horizontal=16, vertical=13),
            border_radius=10,
            bgcolor=self.primary_color if selected else None,
            margin=ft.Margin.only(bottom=4),
            ink=True,
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        )
        button = ft.GestureDetector(
            mouse_cursor=self.click_cursor,
            on_tap=on_click,
            content=container,
        )
        if key:
            # Keep references so _set_active_nav can re-style the right
            # button in place when the user navigates, instead of the
            # sidebar staying frozen on whichever item was built as
            # "selected" the one time it was constructed.
            self._sidebar_nav_refs[key] = (button, container, icon_control, text_control)
        return button

    def _set_active_nav(self, active_key: str):
        """Highlight the sidebar item for the page currently on screen
        and un-highlight the rest. Safe to call even before the sidebar
        exists (e.g. during initial build)."""
        for key, (button, container, icon_control, text_control) in self._sidebar_nav_refs.items():
            is_selected = key == active_key
            container.bgcolor = self.primary_color if is_selected else None
            icon_control.color = ft.Colors.WHITE if is_selected else ft.Colors.with_opacity(0.65, ft.Colors.WHITE)
            text_control.color = ft.Colors.WHITE if is_selected else ft.Colors.with_opacity(0.75, ft.Colors.WHITE)
            text_control.weight = ft.FontWeight.W_600 if is_selected else ft.FontWeight.W_400
        if self._sidebar_nav_refs:
            self.page.update()

    def _create_field_container(self, label: str, control: ft.Control) -> ft.Container:
        """Create a labeled form field container"""
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(label, size=13, weight=ft.FontWeight.W_500, color=ft.Colors.GREY_700),
                    ft.Container(
                        content=control,
                        margin=ft.Margin.only(top=5),
                    ),
                ],
                spacing=0,
            ),
            expand=True,
        )

    # ========== COVER IMAGE ==========

    def _build_cover_picker(self) -> ft.Container:
        """Small cover box + buttons, placed at the start of the form.
        Clicking 'انتخاب جلد' opens the OS file picker; the chosen image is
        copied into the app's data folder and previewed here immediately."""
        self.cover_preview_box = self._cover_image_control(
            self.selected_cover_path, width=110, height=150, radius=10
        )

        choose_btn = ft.TextButton(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.IMAGE_ROUNDED, size=16, color=self.primary_color),
                    ft.Text("انتخاب جلد", size=12, color=self.primary_color),
                ],
                spacing=4,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4, vertical=4)),
            on_click=self._handle_pick_cover,
        )

        remove_btn = ft.TextButton(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, size=16, color=ft.Colors.RED_400),
                    ft.Text("حذف جلد", size=12, color=ft.Colors.RED_400),
                ],
                spacing=4,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4, vertical=4)),
            on_click=self._handle_remove_cover,
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text("جلد کتاب", size=13, weight=ft.FontWeight.W_500, color=ft.Colors.GREY_700),
                    ft.Container(content=self.cover_preview_box, margin=ft.Margin.only(top=5)),
                    choose_btn,
                    remove_btn,
                ],
                spacing=2,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=130,
        )

    def _cover_image_control(
        self, path: Optional[str], width: int = 110, height: int = 150, radius: int = 10
    ) -> ft.Container:
        """Returns a fixed-size box showing the cover image (read from disk
        and inlined as base64, so it displays the same on desktop and in the
        browser) or a placeholder icon if there's no cover yet."""
        data = self._read_image_bytes(path)
        if data:
            content = ft.Image(
                src=data,
                fit=ft.BoxFit.COVER,
                width=width,
                height=height,
                border_radius=radius,
            )
        else:
            content = ft.Icon(
                ft.Icons.MENU_BOOK_ROUNDED,
                size=min(width, height) * 0.45,
                color=ft.Colors.GREY_400,
            )
        return ft.Container(
            content=content,
            width=width,
            height=height,
            border_radius=radius,
            bgcolor=None if data else self.page_bg,
            border=ft.Border.all(1, "#E5E7EB"),
            alignment=ft.Alignment.CENTER,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )

    def _read_image_bytes(self, path: Optional[str]) -> Optional[bytes]:
        """Reads an image file off disk as raw bytes (ft.Image.src accepts
        raw bytes directly), or None if there's no path / the file can't be
        read (e.g. it was moved or deleted outside the app)."""
        if not path or not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as f:
                return f.read()
        except OSError:
            return None

    async def _handle_pick_cover(self, e):
        """Opens the native file picker for images. with_data=True reads the
        file's bytes directly in the result, which works whether the app is
        running as a desktop window or in a browser tab — no separate
        upload step needed."""
        try:
            files = await self.cover_picker.pick_files(
                dialog_title="انتخاب تصویر جلد",
                file_type=ft.FilePickerFileType.IMAGE,
                allow_multiple=False,
                with_data=True,
            )
        except Exception:
            self.show_error("امکان انتخاب تصویر در این محیط وجود ندارد")
            return

        if not files:
            return

        picked = files[0]
        try:
            saved_path = self._save_cover_bytes(picked.bytes, picked.name)
        except Exception:
            self.show_error("خطا در ذخیره تصویر جلد")
            return

        self.selected_cover_path = saved_path
        self._refresh_cover_preview()

    def _save_cover_bytes(self, data: bytes, original_name: str) -> str:
        """Copies the picked image's bytes into the app's data folder under
        a 'covers' subfolder, with a unique filename so different books'
        covers never collide."""
        from database import _get_app_data_dir

        covers_dir = os.path.join(_get_app_data_dir(), "covers")
        os.makedirs(covers_dir, exist_ok=True)

        ext = os.path.splitext(original_name or "")[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"):
            ext = ".jpg"

        dest_path = os.path.join(covers_dir, f"{uuid.uuid4().hex}{ext}")
        with open(dest_path, "wb") as f:
            f.write(data)
        return dest_path

    def _handle_remove_cover(self, e):
        """Clears the cover from the form (does not delete the file on
        disk, in case it's still referenced elsewhere)."""
        self.selected_cover_path = ""
        self._refresh_cover_preview()

    def _refresh_cover_preview(self):
        """Redraws the cover preview box in the form to reflect
        self.selected_cover_path."""
        if not self.cover_preview_box:
            return
        fresh = self._cover_image_control(self.selected_cover_path, width=110, height=150, radius=10)
        self.cover_preview_box.content = fresh.content
        self.cover_preview_box.bgcolor = fresh.bgcolor
        self.cover_preview_box.update()

    def _create_date_field_container(self, label: str, field: ft.TextField, target: str) -> ft.Container:
        """Labeled date field with a calendar icon button that opens the shared
        DatePicker. `target` is 'start' or 'end' — tells _date_changed which
        field to fill in. The TextField itself stays fully editable, so typing
        a Persian/Jalali date manually still works fine."""
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(label, size=13, weight=ft.FontWeight.W_500, color=ft.Colors.GREY_700),
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Container(content=field, expand=True),
                                ft.IconButton(
                                    icon=ft.Icons.CALENDAR_MONTH_ROUNDED,
                                    icon_color=self.primary_color,
                                    tooltip="انتخاب تاریخ از تقویم",
                                    on_click=lambda e, t=target: self._open_date_picker(t),
                                    mouse_cursor=self.click_cursor,
                                ),
                            ],
                            spacing=0,
                        ),
                        margin=ft.Margin.only(top=5),
                    ),
                ],
                spacing=0,
            ),
            expand=True,
        )

    def _make_start_date_container(self) -> ft.Container:
        self.start_date_container = self._create_date_field_container(
            "تاریخ شروع", self.start_date_field, "start"
        )
        return self.start_date_container

    def _make_end_date_container(self) -> ft.Container:
        self.end_date_container = self._create_date_field_container(
            "تاریخ پایان", self.end_date_field, "end"
        )
        return self.end_date_container

    def _apply_date_visibility(self, status: Optional[str]):
        """Show/hide the start/end date fields based on book status.
        Dates don't make sense for a book that hasn't been started yet."""
        hide = status == "نخوانده"
        if self.start_date_container:
            self.start_date_container.visible = not hide
        if self.end_date_container:
            self.end_date_container.visible = not hide

    def _on_status_change(self, e):
        """When status is set to 'نخوانده' (unread), hide the date fields
        and clear any dates already entered, since an unread book has no
        start/end date."""
        status = self.status_dropdown.value if self.status_dropdown else None
        self._apply_date_visibility(status)
        if status == "نخوانده":
            if self.start_date_field:
                self.start_date_field.value = ""
            if self.end_date_field:
                self.end_date_field.value = ""
        self.page.update()

    def _create_progress_container(self) -> ft.Container:
        """Create progress slider container"""
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("پیشرفت", size=13, weight=ft.FontWeight.W_500, color=ft.Colors.GREY_700),
                            self.progress_label,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self.progress_slider,
                ],
                spacing=5,
            ),
            expand=True,
        )

    def _on_progress_change(self, e):
        """Update progress percentage label"""
        if self.progress_label:
            self.progress_label.value = f"{int(e.control.value)}%"
            self.page.update()

    PERSIAN_MONTHS = [
        "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
        "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
    ]
    PERSIAN_WEEKDAYS = ["ش", "ی", "د", "س", "چ", "پ", "ج"]  # starts Saturday

    @staticmethod
    def _shamsi_to_ordinal(jy: int, jm: int, jd: int) -> int:
        """Absolute linear day-count for a Shamsi (Jalali) date — pure
        Shamsi-calendar arithmetic (33-year leap cycle), no Gregorian
        conversion anywhere. Two Shamsi dates' ordinals can be subtracted
        to get an exact day difference (correctly handling every month
        length and every leap-year boundary, verified against known
        Nowruz reference dates and consecutive-day differences), which is
        all "was this within the last N days" needs — there's no reason
        to round-trip through the Gregorian calendar for that."""
        jy2 = jy + 1595
        days = -355668 + (365 * jy2) + ((jy2 // 33) * 8) + (((jy2 % 33) + 3) // 4) + jd
        if jm < 7:
            days += (jm - 1) * 31
        else:
            days += ((jm - 7) * 30) + 186
        return days

    @staticmethod
    def _gregorian_to_jalali(gy: int, gm: int, gd: int):
        """Convert a Gregorian date to Shamsi (year, month, day). The
        ONLY place this app ever touches the Gregorian calendar: Python's
        system clock (datetime.now()) is inherently Gregorian, so "what
        is today in Shamsi terms" has to start from it — but that's the
        sole entry point. Everything else (every stored book date, all
        comparisons, all arithmetic) stays in Shamsi via _shamsi_to_ordinal
        and _shamsi_ymd below; nothing about a book's own date is ever
        converted to Gregorian."""
        g_days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        gy2 = gy - 1600
        gm2 = gm - 1
        gd2 = gd - 1
        g_day_no = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
        for i in range(gm2):
            g_day_no += g_days_in_month[i]
        if gm2 > 1 and ((gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)):
            g_day_no += 1
        g_day_no += gd2
        j_day_no = g_day_no - 79
        j_np = j_day_no // 12053
        j_day_no %= 12053
        jy = 979 + 33 * j_np + 4 * (j_day_no // 1461)
        j_day_no %= 1461
        if j_day_no >= 366:
            jy += (j_day_no - 1) // 365
            j_day_no = (j_day_no - 1) % 365
        j_days_in_month = [31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, 29]
        i = 0
        while i < 11 and j_day_no >= j_days_in_month[i]:
            j_day_no -= j_days_in_month[i]
            i += 1
        jm = i + 1
        jd = j_day_no + 1
        return jy, jm, jd

    @classmethod
    def _shamsi_ymd(cls, date_str: Optional[str]):
        """Split a stored Shamsi date string ('1405/05/12', tolerant of
        '-' too) into (year, month, day) ints — no calendar conversion,
        the string already IS Shamsi. Returns None if empty/unparseable."""
        if not date_str:
            return None
        parts = date_str.strip().replace("-", "/").split("/")
        if len(parts) != 3:
            return None
        try:
            return int(parts[0]), int(parts[1]), int(parts[2])
        except ValueError:
            return None

    def _open_date_picker(self, target: str):
        """Opens a fully Shamsi (Jalali) calendar popup — not the Gregorian
        one — so everything the user sees and clicks is already in the
        Persian calendar. `target` is 'start' or 'end'."""
        import jdatetime
        self._shamsi_target = target

        # Start on the month of whatever's already typed in the field (if
        # valid), otherwise today's Shamsi month.
        field = self.start_date_field if target == "start" else self.end_date_field
        year, month = None, None
        if field and field.value:
            try:
                parts = field.value.strip().split("/")
                year, month = int(parts[0]), int(parts[1])
            except (ValueError, IndexError):
                pass
        if year is None:
            today = jdatetime.date.today()
            year, month = today.year, today.month

        self._shamsi_year = year
        self._shamsi_month = month
        self._shamsi_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("انتخاب تاریخ", size=16, weight=ft.FontWeight.W_600),
            content=self._build_shamsi_calendar(),
            content_padding=ft.Padding.all(10),
        )
        self._open_dialog(self._shamsi_dialog)

    def _build_shamsi_calendar(self) -> ft.Column:
        """Builds the grid of days for self._shamsi_year/_shamsi_month."""
        import jdatetime

        year, month = self._shamsi_year, self._shamsi_month
        first_day = jdatetime.date(year, month, 1)
        days_in_month = 31 if month <= 6 else (30 if month <= 11 else (
            29 if not jdatetime.date(year, 1, 1).isleap() else 30
        ))
        start_offset = first_day.weekday()  # 0=Saturday

        header = ft.Row(
            controls=[
                ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT_ROUNDED, on_click=self._shamsi_next_month, mouse_cursor=self.click_cursor),
                ft.Text(f"{self.PERSIAN_MONTHS[month - 1]} {year}", size=15, weight=ft.FontWeight.W_600),
                ft.IconButton(icon=ft.Icons.CHEVRON_LEFT_ROUNDED, on_click=self._shamsi_prev_month, mouse_cursor=self.click_cursor),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        )

        weekday_row = ft.Row(
            controls=[
                ft.Container(ft.Text(w, size=12, weight=ft.FontWeight.W_500, color=self.text_secondary),
                             width=36, alignment=ft.Alignment.CENTER)
                for w in self.PERSIAN_WEEKDAYS
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=2,
        )

        cells = [ft.Container(width=36, height=36) for _ in range(start_offset)]
        for day in range(1, days_in_month + 1):
            cells.append(
                ft.GestureDetector(
                    mouse_cursor=self.click_cursor,
                    on_tap=lambda e, d=day: self._shamsi_day_selected(d),
                    content=ft.Container(
                        content=ft.Text(str(day), size=13),
                        width=36,
                        height=36,
                        alignment=ft.Alignment.CENTER,
                        border_radius=18,
                        ink=True,
                    ),
                )
            )

        rows = [
            ft.Row(controls=cells[i:i + 7], alignment=ft.MainAxisAlignment.CENTER, spacing=2)
            for i in range(0, len(cells), 7)
        ]

        return ft.Column(controls=[header, weekday_row, *rows], tight=True, spacing=4)

    def _shamsi_prev_month(self, e):
        self._shamsi_month -= 1
        if self._shamsi_month < 1:
            self._shamsi_month = 12
            self._shamsi_year -= 1
        self._shamsi_dialog.content = self._build_shamsi_calendar()
        self.page.update()

    def _shamsi_next_month(self, e):
        self._shamsi_month += 1
        if self._shamsi_month > 12:
            self._shamsi_month = 1
            self._shamsi_year += 1
        self._shamsi_dialog.content = self._build_shamsi_calendar()
        self.page.update()

    def _shamsi_day_selected(self, day: int):
        date_str = f"{self._shamsi_year:04d}/{self._shamsi_month:02d}/{day:02d}"
        if self._shamsi_target == "start" and self.start_date_field:
            self.start_date_field.value = date_str
            self.start_date_field.update()
        elif self._shamsi_target == "end" and self.end_date_field:
            self.end_date_field.value = date_str
            self.end_date_field.update()
        self._close_dialog(self._shamsi_dialog)

    def _only_numbers(self, e: ft.ControlEvent):
        """Fallback sanitizer for pages_field (input_filter already blocks most
        invalid keystrokes live; this catches programmatic value changes/pastes
        that bypass the filter)."""
        value = e.control.value or ""
        digits = "".join(ch for ch in value if ch.isdigit())
        if digits != value:
            e.control.value = digits
            e.control.update()

    def _validate_rating(self) -> bool:
        """Returns True if rating_field is empty (unrated) or a single digit 1-5."""
        if not self.rating_field or not self.rating_field.value:
            return True
        value = self.rating_field.value.strip()
        return value.isdigit() and 1 <= int(value) <= 5



    # ========== EVENT HANDLERS ==========

    def _handle_add_book(self, e):
        """Handle add book button click"""
        if not self._validate_rating():
            self.show_error("امتیاز باید عددی بین 1 تا 5 باشد")
            return
        if self.on_add_book:
            form_data = self.get_form_data()
            self.on_add_book(form_data)
            self._clear_form()

    def _handle_edit_book(self, e):
        """Handle edit book button click"""
        if not self.selected_book_id:
            self.show_error("برای ویرایش، ابتدا یک کتاب را از لیست انتخاب کنید")
            return
        if not self._validate_rating():
            self.show_error("امتیاز باید عددی بین 1 تا 5 باشد")
            return
        if self.on_edit_book:
            form_data = self.get_form_data()
            form_data["id"] = self.selected_book_id
            self.on_edit_book(form_data)
            self._clear_form()

    def _handle_delete_book(self, e):
        """Handle delete book button click — confirms before deleting,
        since this can't be undone."""
        if not self.selected_book_id:
            self.show_error("برای حذف، ابتدا یک کتاب را از لیست انتخاب کنید")
            return

        book_id = self.selected_book_id
        book_title = self.title_field.value if self.title_field else ""

        def do_delete(ev):
            self._close_dialog(dlg)
            if self.on_delete_book:
                self.on_delete_book(book_id)
                self._clear_form()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("حذف این کتاب؟"),
            content=ft.Text(
                f"«{book_title}» برای همیشه حذف می‌شود. این عمل قابل بازگشت نیست."
                if book_title else "این کتاب برای همیشه حذف می‌شود. این عمل قابل بازگشت نیست."
            ),
            actions=[
                ft.TextButton("انصراف", on_click=lambda ev: self._close_dialog(dlg)),
                ft.TextButton("حذف کن", style=ft.ButtonStyle(color=ft.Colors.RED_600), on_click=do_delete),
            ],
        )
        self._open_dialog(dlg)

    def _handle_clear_form(self, e):
        """Handle clear form button click"""
        self._clear_form()

    def _clear_form(self):
        """Clear all form fields and any table selection"""
        self.selected_book_id = None
        if self.title_field:
            self.title_field.value = ""
        if self.author_field:
            self.author_field.value = ""
        if self.pages_field:
            self.pages_field.value = ""
        if self.status_dropdown:
            self.status_dropdown.value = (self.preferences or {}).get("default_status") or None
        if self.rating_field:
            self.rating_field.value = ""
        if self.category_field:
            self.category_field.value = ""
        if self.progress_slider:
            self.progress_slider.value = 0
        if self.progress_label:
            self.progress_label.value = "0%"
        if self.start_date_field:
            self.start_date_field.value = ""
        if self.end_date_field:
            self.end_date_field.value = ""
        if self.notes_field:
            self.notes_field.value = ""
        if self.translator_field:
            self.translator_field.value = ""
        if self.publisher_field:
            self.publisher_field.value = ""
        if self.publish_date_field:
            self.publish_date_field.value = ""
        if self.print_edition_field:
            self.print_edition_field.value = ""
        if self.public_checkbox:
            self.public_checkbox.value = False
        self.selected_cover_path = ""
        self._refresh_cover_preview()
        self._apply_date_visibility(None)
        if self.books_table:
            for r in self.books_table.rows:
                r.selected = False
        self.page.update()

    # ========== PUBLIC API METHODS ==========

    def get_form_data(self) -> Dict[str, Any]:
        """
        Get current form data as dictionary

        Returns:
            Dictionary with all form field values
        """
        return {
            "title": self.title_field.value if self.title_field else "",
            "author": self.author_field.value if self.author_field else "",
            "pages": self.pages_field.value if self.pages_field else "",
            "status": self.status_dropdown.value if self.status_dropdown else "",
            "rating": self.rating_field.value if self.rating_field else "",
            "category": self.category_field.value if self.category_field else "",
            "progress": int(self.progress_slider.value) if self.progress_slider else 0,
            "start_date": self.start_date_field.value if self.start_date_field else "",
            "end_date": self.end_date_field.value if self.end_date_field else "",
            "notes": self.notes_field.value if self.notes_field else "",
            "cover_path": self.selected_cover_path or "",
            "translator": self.translator_field.value if self.translator_field else "",
            "publisher": self.publisher_field.value if self.publisher_field else "",
            "publish_date": self.publish_date_field.value if self.publish_date_field else "",
            "print_edition": self.print_edition_field.value if self.print_edition_field else "",
            "is_public": bool(self.public_checkbox.value) if self.public_checkbox else False,
        }

    def update_books_table(self, books: List[Dict[str, Any]]):
        """
        Update the books table with data from database

        Args:
            books: List of dictionaries containing book data
        """
        self._all_books = books or []

        if self.results_count_text:
            count = len(books or [])
            if getattr(self, "_filters_active", False):
                self.results_count_text.value = f"{count} کتاب با فیلترهای فعلی"
            else:
                self.results_count_text.value = f"{count} کتاب"

        if self._weekly_stat_text:
            self._weekly_stat_text.value = self._weekly_progress_text()

        if not self.books_table:
            return

        self.books_table.rows.clear()

        if self.table_empty_state:
            self.table_empty_state.visible = (len(books) == 0)
            is_real_search = bool(self.search_field and (self.search_field.value or "").strip())
            if len(books) == 0 and not is_real_search:
                # Library is genuinely empty (not just a search with no
                # matches) — a friendlier, actionable first-run message.
                self.table_empty_state.content = ft.Column(
                    controls=[
                        ft.Icon(ft.Icons.AUTO_STORIES_ROUNDED, size=44, color=self.primary_color),
                        ft.Text("کتابخانه‌ات هنوز خالیه!", size=15, weight=ft.FontWeight.BOLD, color=self.text_primary),
                        ft.Text("اولین کتابت رو از فرم پایین همین صفحه اضافه کن", size=13, color=ft.Colors.GREY_500),
                        ft.Container(height=8),
                        ft.ElevatedButton(
                            "افزودن اولین کتاب",
                            icon=ft.Icons.ADD_ROUNDED,
                            bgcolor=self.primary_color,
                            color=ft.Colors.WHITE,
                            on_click=lambda e: self.title_field.focus() if self.title_field else None,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                )
            else:
                is_filtered = getattr(self, "_filters_active", False)
                empty_controls = [
                    ft.Icon(ft.Icons.SEARCH_OFF_ROUNDED, size=40, color=self.border_subtle),
                    ft.Text("کتابی یافت نشد", size=14, color=ft.Colors.GREY_500),
                ]
                if is_filtered:
                    empty_controls.append(
                        ft.TextButton(
                            "پاک کردن فیلترها",
                            icon=ft.Icons.CLEAR_ROUNDED,
                            on_click=lambda e: self._clear_filters(),
                        )
                    )
                self.table_empty_state.content = ft.Column(
                    controls=empty_controls,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                )

        for book in books:
            row = ft.DataRow(
                cells=[
                    ft.DataCell(self._cover_image_control(book.get("cover_path"), width=34, height=46, radius=6)),
                    ft.DataCell(ft.Text(str(book.get("id", "")))),
                    ft.DataCell(ft.Text(str(book.get("title", "")))),
                    ft.DataCell(ft.Text(str(book.get("author", "")))),
                    ft.DataCell(ft.Text(str(book.get("pages", "")))),
                    ft.DataCell(ft.Text(str(book.get("status", "")))),
                    ft.DataCell(ft.Text(str(book.get("rating", "")))),
                    ft.DataCell(ft.Text(f"{book.get('progress', 0)}%")),
                    ft.DataCell(ft.Text(str(book.get("category", "")))),
                    ft.DataCell(ft.Text(str(book.get("translator", "")))),
                    ft.DataCell(ft.Text(str(book.get("publisher", "")))),
                    ft.DataCell(ft.Text(str(book.get("publish_date", "")))),
                    ft.DataCell(ft.Text(str(book.get("print_edition", "")))),
                ],
                data=book.get("id"),
                selected=(book.get("id") == self.selected_book_id),
                on_select_change=lambda e, b=book: self._select_book_row(b),
            )
            self.books_table.rows.append(row)

        self.page.update()

    def _select_book_row(self, book: Dict[str, Any]):
        """Called when a row's checkbox is toggled in the books table.
        Loads that book into the form so it can be edited or deleted."""
        self.selected_book_id = book.get("id")
        self.set_form_data(book)

        # Reflect the selection visually: only the clicked row stays checked.
        if self.books_table:
            for r in self.books_table.rows:
                r.selected = (r.data == self.selected_book_id)
            self.page.update()

    def update_dashboard_stats(self, stats: Dict[str, Any]):
        """
        Update dashboard statistics cards

        Args:
            stats: Dictionary with keys: total, read, reading, unread, pages
        """
        stat_mapping = {
            "total": stats.get("total", "--"),
            "read": stats.get("read", "--"),
            "reading": stats.get("reading", "--"),
            "unread": stats.get("unread", "--"),
            "pages": stats.get("pages", "--"),
        }

        for key, value in stat_mapping.items():
            if key in self.stat_labels:
                self.stat_labels[key].value = str(value)

        self.page.update()

    def set_form_data(self, book_data: Dict[str, Any]):
        """
        Populate form with book data for editing

        Args:
            book_data: Dictionary with book information
        """
        if self.title_field:
            self.title_field.value = book_data.get("title", "")
        if self.author_field:
            self.author_field.value = book_data.get("author", "")
        if self.pages_field:
            self.pages_field.value = str(book_data.get("pages", ""))
        if self.status_dropdown:
            self.status_dropdown.value = book_data.get("status", "")
        if self.rating_field:
            self.rating_field.value = str(book_data.get("rating", ""))
        if self.category_field:
            self.category_field.value = book_data.get("category", "")
        if self.progress_slider:
            self.progress_slider.value = float(book_data.get("progress", 0))
        if self.progress_label:
            self.progress_label.value = f"{int(book_data.get('progress', 0))}%"
        if self.start_date_field:
            self.start_date_field.value = book_data.get("start_date", "")
        if self.end_date_field:
            self.end_date_field.value = book_data.get("end_date", "")
        if self.notes_field:
            self.notes_field.value = book_data.get("notes", "")
        if self.translator_field:
            self.translator_field.value = book_data.get("translator", "") or ""
        if self.publisher_field:
            self.publisher_field.value = book_data.get("publisher", "") or ""
        if self.publish_date_field:
            self.publish_date_field.value = book_data.get("publish_date", "") or ""
        if self.print_edition_field:
            self.print_edition_field.value = book_data.get("print_edition", "") or ""
        if self.public_checkbox:
            self.public_checkbox.value = bool(book_data.get("is_public", False))

        self.selected_cover_path = book_data.get("cover_path") or ""
        self._refresh_cover_preview()

        self._apply_date_visibility(book_data.get("status", ""))

        self.page.update()
    def show_books_page(self):

        self._set_active_nav("books")
        self.content_area.content = self._build_main_content()

        self.page.update()

        # Re-populate with current data — rebuilding the page above creates
        # a fresh, empty table, and without this the user would have to
        # click "بروزرسانی" manually every time they navigate here.
        if self.on_update_dashboard:
            self.on_update_dashboard()


   
    def show_error(self, message: str):
        """Show error message to user as a red SnackBar."""
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_400,
            open=True,
        )
        self.page.show_dialog(snack)

    def show_success(self, message: str):
        """Show success message to user as a green SnackBar."""
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE, selectable=True),
            bgcolor=ft.Colors.GREEN_600,
            duration=ft.Duration(seconds=5),
            open=True,
        )
        self.page.show_dialog(snack)
    # Curated color presets: (label, primary, accent)
    THEME_PRESETS = [
        ("گلبرگ و طلایی", "#5B3A54", "#C9932F"),
        ("اقیانوسی", "#1B4B5A", "#4FB0A8"),
        ("جنگلی", "#2F5233", "#8FAE59"),
        ("خاک‌رس گرم", "#A2533D", "#E0A458"),
        ("یاقوتی", "#7A2E44", "#D88C9A"),
        ("زغالی کلاسیک", "#3B3F45", "#8A8F98"),
    ]

    # Pointer styles the user can pick in Settings > نشانگر ماوس. Flet/Flutter
    # only exposes the OS's built-in cursor shapes (no arbitrary custom
    # images), so these are 10 distinct system shapes plus the standard
    # arrow — applied to the app's own clickable cards/buttons wherever
    # a custom mouse_cursor is supported.
    # (key, label, ft.MouseCursor value)
    CURSOR_OPTIONS = [
        ("standard", "استاندارد (پیش‌فرض سیستم)", ft.MouseCursor.BASIC),
        ("click", "دست (کلیک)", ft.MouseCursor.CLICK),
        ("grab", "گرفتن (Grab)", ft.MouseCursor.GRAB),
        ("precise", "نشانه‌گیر دقیق", ft.MouseCursor.PRECISE),
        ("cell", "سلولی", ft.MouseCursor.CELL),
        ("copy", "کپی", ft.MouseCursor.COPY),
        ("zoom", "بزرگ‌نمایی", ft.MouseCursor.ZOOM_IN),
        ("help", "راهنما", ft.MouseCursor.HELP),
        ("scroll", "پیمایش همه‌جهته", ft.MouseCursor.ALL_SCROLL),
        ("menu", "منوی زمینه", ft.MouseCursor.CONTEXT_MENU),
        ("wait", "در حال بارگذاری", ft.MouseCursor.WAIT),
    ]

    @property
    def click_cursor(self):
        """The currently-selected pointer style (Settings > نشانگر ماوس),
        falling back to the normal hand/click cursor if nothing was
        chosen yet."""
        key = (self.preferences or {}).get("cursor_style", "click")
        mapping = {k: v for k, _, v in self.CURSOR_OPTIONS}
        return mapping.get(key, ft.MouseCursor.CLICK)

    def _build_cursor_tab(self) -> ft.Column:
        current_key = (self.preferences or {}).get("cursor_style", "click")
        swatches = []
        for key, label, cursor_value in self.CURSOR_OPTIONS:
            is_current = key == current_key
            swatches.append(
                ft.GestureDetector(
                    mouse_cursor=cursor_value,
                    on_tap=lambda e, k=key: self._handle_cursor_pick(k),
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Icon(ft.Icons.NEAR_ME_ROUNDED, size=22, color=self.primary_color if is_current else ft.Colors.GREY_400),
                                ft.Text(label, size=12, color=self.text_primary, weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER),
                                ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=14, color=self.primary_color) if is_current else ft.Container(height=14),
                            ],
                            spacing=6,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=14,
                        width=130,
                        border_radius=12,
                        bgcolor=self.surface_color,
                        border=ft.Border.all(2, self.primary_color if is_current else "#EEF0F5"),
                        ink=True,
                        animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
                    ),
                )
            )

        return ft.Column(
            controls=[
                self._settings_card(
                    "نشانگر ماوس",
                    "یک شکل برای اشاره‌گر ماوس روی دکمه‌ها و کارت‌های برنامه انتخاب کن — رد هر گزینه با موس آن شکل را نشان می‌دهد",
                    [ft.Row(controls=swatches, spacing=12, wrap=True)],
                ),
            ],
        )

    def _handle_cursor_pick(self, key: str):
        if self.on_save_preferences:
            self.on_save_preferences({"cursor_style": key})
        self.preferences = {**(self.preferences or {}), "cursor_style": key}
        self.show_success("نشانگر ماوس تغییر کرد")
        self.show_settings_page()

    def show_settings_page(self):
        self._set_active_nav("settings")
        self.content_area.content = self._build_settings_content()
        self.page.update()

    def _build_settings_content(self) -> ft.Container:
        """Settings page: tabs for Appearance / Profile / Book Preferences
        / Data / Notifications / Mouse Pointer."""
        tab_defs = [
            ("ظاهر برنامه", ft.Icons.PALETTE_ROUNDED, self._build_appearance_tab),
            ("پروفایل", ft.Icons.PERSON_ROUNDED, self._build_profile_tab),
            ("ترجیحات کتاب", ft.Icons.TUNE_ROUNDED, self._build_book_prefs_tab),
            ("داده‌ها", ft.Icons.STORAGE_ROUNDED, self._build_data_tab),
            ("اعلان‌ها", ft.Icons.NOTIFICATIONS_ROUNDED, self._build_notifications_tab),
            ("نشانگر ماوس", ft.Icons.MOUSE_ROUNDED, self._build_cursor_tab),
        ]

        tabs = ft.Tabs(
            length=len(tab_defs),
            selected_index=0,
            animation_duration=250,
            expand=True,
            content=ft.Column(
                expand=True,
                controls=[
                    ft.TabBar(
                        tabs=[ft.Tab(label=label, icon=icon) for label, icon, _ in tab_defs],
                        label_color=self.primary_color,
                        indicator_color=self.primary_color,
                    ),
                    ft.TabBarView(
                        expand=True,
                        controls=[
                            ft.Container(content=builder(), padding=ft.Padding.only(top=20), expand=True)
                            for _, _, builder in tab_defs
                        ],
                    ),
                ],
            ),
        )
        return ft.Container(
            content=ft.Column(controls=[tabs], scroll=ft.ScrollMode.AUTO, expand=True),
            padding=30,
            expand=True,
            bgcolor=self.page_bg,
        )

    def _settings_card(self, title: str, subtitle: str, controls: List[ft.Control]) -> ft.Container:
        """Shared card shell used by every settings tab, so they look consistent."""
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=16, weight=ft.FontWeight.BOLD, color=self.text_primary),
                    ft.Text(subtitle, size=12, color=self.text_muted) if subtitle else ft.Container(height=0),
                    ft.Container(height=16),
                    *controls,
                ],
            ),
            bgcolor=self.surface_color,
            border_radius=14,
            padding=24,
            shadow=ft.BoxShadow(spread_radius=0, blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK)),
        )

    def _build_appearance_tab(self) -> ft.Column:
        swatches = []
        for label, primary, accent in self.THEME_PRESETS:
            is_current = primary == self.primary_color
            swatches.append(
                ft.GestureDetector(
                    mouse_cursor=self.click_cursor,
                    on_tap=lambda e, p=primary, a=accent: self._handle_theme_pick(p, a),
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Container(width=28, height=28, bgcolor=primary, border_radius=8),
                                        ft.Container(width=28, height=28, bgcolor=accent, border_radius=8),
                                    ],
                                    spacing=6,
                                ),
                                ft.Text(label, size=13, color=self.text_primary, weight=ft.FontWeight.W_500),
                                ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=16, color=self.primary_color) if is_current else ft.Container(height=16),
                            ],
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=16,
                        border_radius=12,
                        bgcolor=self.surface_color,
                        border=ft.Border.all(2, self.primary_color if is_current else "#EEF0F5"),
                        ink=True,
                        animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
                    ),
                )
            )

        return ft.Column(
            controls=[
                self._settings_card(
                    "رنگ‌بندی برنامه",
                    "یک ترکیب رنگی را انتخاب کنید تا در کل برنامه اعمال شود",
                    [ft.Row(controls=swatches, spacing=15, wrap=True)],
                ),
            ],
        )

    def _build_profile_tab(self) -> ft.Column:
        user = self.current_user or {}
        current_pw = ft.TextField(hint_text="رمز عبور فعلی", password=True, can_reveal_password=True, border_color=self.border_subtle, focused_border_color=self.primary_color, border_radius=8)
        new_pw = ft.TextField(hint_text="رمز عبور جدید (حداقل ۸ کاراکتر)", password=True, can_reveal_password=True, border_color=self.border_subtle, focused_border_color=self.primary_color, border_radius=8)

        def submit_change(e):
            if self.on_change_password:
                self.on_change_password(current_pw.value or "", new_pw.value or "")
                current_pw.value = ""
                new_pw.value = ""
                self.page.update()

        return ft.Column(
            controls=[
                self._settings_card(
                    "اطلاعات حساب",
                    "",
                    [
                        ft.Row(controls=[ft.Icon(ft.Icons.BADGE_ROUNDED, size=18, color=self.primary_color), ft.Text("نام کاربری:", size=13, color=self.text_secondary), ft.Text(user.get("username", "-"), size=13, weight=ft.FontWeight.W_600, color=self.text_primary)], spacing=8),
                        ft.Container(height=8),
                        ft.Row(controls=[ft.Icon(ft.Icons.EMAIL_ROUNDED, size=18, color=self.primary_color), ft.Text("ایمیل:", size=13, color=self.text_secondary), ft.Text(user.get("email", "-"), size=13, weight=ft.FontWeight.W_600, color=self.text_primary)], spacing=8),
                    ],
                ),
                ft.Container(height=15),
                self._settings_card(
                    "تغییر رمز عبور",
                    "برای امنیت بیشتر، رمز عبور فعلی را وارد کنید",
                    [
                        current_pw,
                        ft.Container(height=10),
                        new_pw,
                        ft.Container(height=14),
                        ft.ElevatedButton("تغییر رمز عبور", bgcolor=self.primary_color, color=ft.Colors.WHITE, on_click=submit_change),
                    ],
                ),
            ],
        )

    def _build_book_prefs_tab(self) -> ft.Column:
        prefs = self.preferences or {}
        default_status = ft.Dropdown(
            value=prefs.get("default_status", "نخوانده"),
            options=[
                ft.DropdownOption(key="نخوانده", text="نخوانده"),
                ft.DropdownOption(key="در حال مطالعه", text="در حال مطالعه"),
                ft.DropdownOption(key="خوانده شده", text="خوانده شده"),
            ],
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
        )

        def save(e):
            if self.on_save_preferences:
                self.on_save_preferences({"default_status": default_status.value})
                self.show_success("ترجیحات ذخیره شد")

        return ft.Column(
            controls=[
                self._settings_card(
                    "پیش‌فرض کتاب جدید",
                    "این وضعیت هنگام افزودن یک کتاب تازه از قبل انتخاب‌شده خواهد بود",
                    [
                        self._create_field_container("وضعیت پیش‌فرض", default_status),
                        ft.Container(height=14),
                        ft.ElevatedButton("ذخیره ترجیحات", bgcolor=self.primary_color, color=ft.Colors.WHITE, on_click=save),
                    ],
                ),
            ],
        )

    def _build_data_tab(self) -> ft.Column:
        def do_export(e):
            if self.on_export_excel:
                self.on_export_excel(e)

        async def do_import(e):
            try:
                files = await self._import_picker.pick_files(
                    dialog_title="انتخاب فایل اکسل",
                    allowed_extensions=["xlsx"],
                    allow_multiple=False,
                )
            except Exception:
                self.show_error("امکان انتخاب فایل در این محیط وجود ندارد")
                return
            if files and self.on_import_excel:
                self.on_import_excel(files[0].path)

        def confirm_clear(e):
            def yes_clear(e2):
                self._close_dialog(dlg)
                if self.on_clear_data:
                    self.on_clear_data()

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("پاک کردن همه‌ی داده‌ها؟"),
                content=ft.Text("این کار همه‌ی کتاب‌های ثبت‌شده را برای همیشه حذف می‌کند. این عمل قابل بازگشت نیست."),
                actions=[
                    ft.TextButton("انصراف", on_click=lambda e2: self._close_dialog(dlg)),
                    ft.TextButton("پاک کن", style=ft.ButtonStyle(color=ft.Colors.RED_600), on_click=yes_clear),
                ],
            )
            self._open_dialog(dlg)

        return ft.Column(
            controls=[
                self._settings_card(
                    "خروجی و ورودی اکسل",
                    "کتابخانه‌ات را به فایل اکسل ذخیره کن یا از یک فایل قبلی بازیابی کن",
                    [
                        ft.Row(
                            controls=[
                                ft.ElevatedButton("خروجی Excel", icon=ft.Icons.DOWNLOAD_ROUNDED, bgcolor=self.primary_color, color=ft.Colors.WHITE, on_click=do_export),
                                ft.OutlinedButton("وارد کردن از Excel", icon=ft.Icons.UPLOAD_ROUNDED, on_click=do_import),
                            ],
                            spacing=12,
                        ),
                    ],
                ),
                ft.Container(height=15),
                self._settings_card(
                    "پاک کردن داده‌ها",
                    "همه‌ی کتاب‌های ثبت‌شده را حذف کن (غیرقابل بازگشت)",
                    [
                        ft.OutlinedButton(
                            "پاک کردن همه‌ی کتاب‌ها",
                            icon=ft.Icons.DELETE_FOREVER_ROUNDED,
                            style=ft.ButtonStyle(color=ft.Colors.RED_600, side=ft.BorderSide(1, ft.Colors.RED_300)),
                            on_click=confirm_clear,
                        ),
                    ],
                ),
            ],
        )

    def _build_notifications_tab(self) -> ft.Column:
        prefs = self.preferences or {}

        def toggle_changed(e):
            if self.on_save_preferences:
                self.on_save_preferences({"notifications_enabled": e.control.value})

        return ft.Column(
            controls=[
                self._settings_card(
                    "یادآوری مطالعه",
                    "وقتی فعال باشد، هنگام باز کردن برنامه یک یادآوری دوستانه درباره‌ی کتاب‌های در حال خواندن نشان داده می‌شود",
                    [
                        ft.Switch(
                            label="نمایش یادآوری‌ها",
                            value=prefs.get("notifications_enabled", True),
                            active_color=self.primary_color,
                            on_change=toggle_changed,
                        ),
                    ],
                ),
            ],
        )

    def _handle_theme_pick(self, primary: str, accent: str):
        if self.on_apply_theme:
            self.on_apply_theme(primary, accent)

    def apply_theme(self, primary: str, accent: str):
        """Rebuild the whole UI (sidebar/header/content) with new colors,
        then land back on Settings so the user sees the change applied."""
        self.primary_color = primary
        self.accent_color = accent
        self.page.controls.clear()
        self._show_main_app()
        if self.on_update_dashboard:
            self.on_update_dashboard()
        self.show_settings_page()
        self.show_success("رنگ‌بندی جدید اعمال شد")

    # ========== LIBRARY ASSISTANT (built-in helper, not a real/online AI) ==========

    def show_assistant_page(self):
        self._set_active_nav("assistant")
        self.content_area.content = self._build_assistant_content()
        self.page.update()

    def _pick_book_of_the_day(self) -> Optional[Dict[str, Any]]:
        import random
        candidates = [b for b in self._all_books if b.get("status") != "خوانده شده"]
        pool = candidates or self._all_books
        return random.choice(pool) if pool else None

    def _build_chat_bubble(self, role: str, text: str) -> ft.Row:
        is_user = role == "user"
        bubble = ft.Container(
            content=ft.Text(text, size=13, color=ft.Colors.WHITE if is_user else self.text_primary, selectable=True),
            bgcolor=self.primary_color if is_user else ft.Colors.WHITE,
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            border_radius=ft.BorderRadius(
                top_left=14, top_right=14,
                bottom_left=(4 if is_user else 14),
                bottom_right=(14 if is_user else 4),
            ),
            shadow=ft.BoxShadow(spread_radius=0, blur_radius=6, offset=ft.Offset(0, 2), color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
            width=None,
        )
        return ft.Row(
            controls=[ft.Container(content=bubble, width=340)],
            alignment=ft.MainAxisAlignment.START if is_user else ft.MainAxisAlignment.END,
        )

    def _build_assistant_content(self) -> ft.Container:
        books = self._all_books
        total = len(books)
        read = len([b for b in books if b.get("status") == "خوانده شده"])
        reading = [b for b in books if b.get("status") == "در حال مطالعه"]
        unread = len([b for b in books if b.get("status") == "نخوانده"])

        # ---- "today's pick" ----
        pick = self._pick_book_of_the_day()
        pick_text = ft.Text(
            f"📖 {pick['title']}" + (f" — {pick['author']}" if pick.get("author") else "")
            if pick else "هنوز کتابی ثبت نکرده‌ای. یکی اضافه کن تا پیشنهاد بدم!",
            size=16, weight=ft.FontWeight.W_600, color=self.text_primary,
        )

        def shuffle_pick(e):
            new_pick = self._pick_book_of_the_day()
            pick_text.value = (
                f"📖 {new_pick['title']}" + (f" — {new_pick['author']}" if new_pick.get("author") else "")
                if new_pick else "هنوز کتابی ثبت نکرده‌ای."
            )
            self.page.update()

        pick_card = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.AUTO_AWESOME_ROUNDED, color=self.primary_color, size=20),
                            ft.Text("پیشنهاد امروز برای مطالعه", size=14, weight=ft.FontWeight.BOLD, color=self.text_primary),
                        ],
                        spacing=8,
                    ),
                    ft.Container(height=8),
                    pick_text,
                    ft.Container(height=10),
                    ft.OutlinedButton(
                        "یکی دیگه پیشنهاد بده",
                        icon=ft.Icons.SHUFFLE_ROUNDED,
                        on_click=shuffle_pick,
                    ),
                ],
            ),
            bgcolor=self.surface_color,
            border_radius=14,
            padding=20,
            shadow=ft.BoxShadow(spread_radius=0, blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK)),
        )

        # ---- quick insights, computed locally from your own data ----
        insights: List[str] = []
        if total == 0:
            insights.append("کتابخانه‌ات هنوز خالیه — اولین کتاب رو از پایین همین صفحه‌ی «کتاب‌ها» اضافه کن.")
        else:
            insights.append(f"از {total} کتاب ثبت‌شده، {read} تا رو تمام کرده‌ای. آفرین! 🎉" if read else f"از {total} کتاب ثبت‌شده، هنوز هیچکدوم رو تموم نکرده‌ای — یکی رو شروع کن!")
            if reading:
                titles = "، ".join(b["title"] for b in reading[:3])
                insights.append(f"الان در حال خواندن: {titles}")
            if unread > 5:
                insights.append(f"{unread} کتاب توی صف انتظار داری — شاید وقتشه یکیشون رو شروع کنی 👀")
            categories = [b.get("category") for b in books if b.get("category")]
            if categories:
                top_cat = max(set(categories), key=categories.count)
                insights.append(f"موضوع مورد علاقه‌ات تا الان به نظر «{top_cat}» میاد.")

        insight_rows = [
            ft.Row(
                controls=[ft.Icon(ft.Icons.LIGHTBULB_ROUNDED, size=16, color=self.accent_color), ft.Text(t, size=13, color="#374151")],
                spacing=8,
            )
            for t in insights
        ]

        insights_card = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text("نکته‌های سریع", size=14, weight=ft.FontWeight.BOLD, color=self.text_primary),
                    ft.Container(height=8),
                    ft.Column(controls=insight_rows, spacing=10),
                ],
            ),
            bgcolor=self.surface_color,
            border_radius=14,
            padding=20,
            shadow=ft.BoxShadow(spread_radius=0, blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK)),
        )

        # ---- chat-style Q&A (rule-based, works fully offline — not a
        # real/online AI, just quick pattern-matching over your own data) ----
        if not self._assistant_chat_history:
            self._assistant_chat_history = [
                {
                    "role": "assistant",
                    "text": "سلام! من دستیار محلی کتابخانه‌تم — بدون اینترنت و فقط روی داده‌های خودت کار می‌کنم. یکی از سوال‌های زیر رو بپرس یا سوال خودتو بنویس 👇",
                }
            ]

        self.assistant_chat_list = ft.ListView(
            controls=[self._build_chat_bubble(m["role"], m["text"]) for m in self._assistant_chat_history],
            spacing=10,
            auto_scroll=True,
            height=280,
        )

        question_field = ft.TextField(
            hint_text="مثلاً: چند کتاب خوندم؟ / چی بخونم؟ / پرصفحه‌ترین کتابم چیه؟",
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            expand=True,
        )

        def send_message(text_override: Optional[str] = None):
            text = (text_override if text_override is not None else question_field.value) or ""
            text = text.strip()
            if not text:
                return
            answer = self._answer_assistant_question(text)
            self._assistant_chat_history.append({"role": "user", "text": text})
            self._assistant_chat_history.append({"role": "assistant", "text": answer})
            self.assistant_chat_list.controls.append(self._build_chat_bubble("user", text))
            self.assistant_chat_list.controls.append(self._build_chat_bubble("assistant", answer))
            question_field.value = ""
            self.page.update()

        def ask(e):
            send_message()

        question_field.on_submit = ask

        suggestion_chips = ft.Row(
            controls=[
                ft.Container(
                    content=ft.Text(s, size=12, color=self.primary_color),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=7),
                    bgcolor=ft.Colors.with_opacity(0.08, self.primary_color),
                    border_radius=20,
                    ink=True,
                    on_click=lambda e, s=s: send_message(s),
                )
                for s in [
                    "چند کتاب خوندم؟",
                    "چی بخونم؟",
                    "پرصفحه‌ترین کتابم چیه؟",
                    "بهترین کتابم کدومه؟",
                    "این ماه چند کتاب تموم کردم؟",
                ]
            ],
            wrap=True,
            spacing=8,
            run_spacing=8,
        )

        def clear_chat(e):
            self._assistant_chat_history = []
            self.show_assistant_page()

        qa_card = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE_ROUNDED, size=18, color=self.primary_color),
                                    ft.Text("از دستیار بپرس", size=14, weight=ft.FontWeight.BOLD, color=self.text_primary),
                                ],
                                spacing=8,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.REFRESH_ROUNDED,
                                icon_size=16,
                                tooltip="شروع گفتگوی تازه",
                                on_click=clear_chat,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(
                        "یک دستیار ساده‌ی داخل برنامه — بدون اینترنت، فقط روی داده‌های خودت کار می‌کنه.",
                        size=12, color=ft.Colors.GREY_500,
                    ),
                    ft.Container(height=10),
                    ft.Container(
                        content=self.assistant_chat_list,
                        bgcolor=ft.Colors.with_opacity(0.03, ft.Colors.BLACK),
                        border_radius=10,
                        padding=12,
                    ),
                    ft.Container(height=10),
                    suggestion_chips,
                    ft.Container(height=10),
                    ft.Row(
                        controls=[
                            question_field,
                            ft.ElevatedButton(
                                "بپرس", bgcolor=self.primary_color, color=ft.Colors.WHITE,
                                on_click=ask,
                            ),
                        ],
                        spacing=10,
                    ),
                ],
            ),
            bgcolor=self.surface_color,
            border_radius=14,
            padding=20,
            shadow=ft.BoxShadow(spread_radius=0, blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK)),
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text("دستیار کتابخانه", size=17, weight=ft.FontWeight.BOLD, color=self.text_primary),
                    ft.Text(
                        "یک دستیار ساده و محلی که بر اساس کتاب‌های خودت پیشنهاد و نکته می‌ده — یک هوش مصنوعی واقعی و آنلاین نیست.",
                        size=13, color=self.text_secondary,
                    ),
                    ft.Container(height=20),
                    pick_card,
                    ft.Container(height=15),
                    insights_card,
                    ft.Container(height=15),
                    qa_card,
                ],
                scroll=ft.ScrollMode.AUTO,
            ),
            padding=30,
            expand=True,
            bgcolor=self.page_bg,
        )

    def _answer_assistant_question(self, question: str) -> str:
        """A small keyword-matching 'helper' — entirely local, entirely
        rule-based. It only answers a fixed set of question types about
        the books already in your library; anything outside that list
        gets a polite "I don't know that one" with a reminder of what
        it *can* do. This is intentional — it is NOT a real/online AI
        model and never sends anything anywhere."""
        import random

        q = (question or "").strip()
        books = self._all_books
        ql = q.replace("‌", " ")

        greetings = ["سلام", "درود", "hi", "hello", "سلام دستیار"]
        thanks = ["ممنون", "مرسی", "متشکر", "thanks"]
        help_words = ["چیکار می", "چیکار میتون", "چه کمکی", "راهنما", "چی بلدی", "چیکار بلدی"]

        capabilities = (
            "می‌تونم درباره‌ی این‌ها کمک کنم: تعداد کتاب‌های خونده‌شده/نخونده، "
            "پیشنهاد کتاب بعدی (یا یه پیشنهاد کاملاً تصادفی)، پرصفحه‌ترین کتاب، مجموع صفحات خونده‌شده، "
            "میانگین امتیازها، بهترین‌کتاب از نظر امتیاز، نویسنده‌ی پرتکرار، "
            "تعداد نویسنده‌ها و دسته‌بندی‌های مختلف، و کتاب‌های تمام‌شده‌ی این هفته/ماه/امسال. "
            "چیزهای دیگه (مثل بحث‌های عمومی) رو بلد نیستم — فقط روی کتابخانه‌ی خودت کار می‌کنم."
        )

        if not q:
            return random.choice([
                "یک سوال بنویس، مثلاً «چند کتاب خوندم؟»",
                "چی می‌خوای بدونی؟ مثلاً «چی بخونم؟» رو امتحان کن.",
            ])

        if any(k in ql for k in greetings) and len(ql) < 20:
            return random.choice([
                f"سلام! من یه دستیار ساده و محلی‌ام، نه یک هوش مصنوعی واقعی. {capabilities}",
                f"سلام رفیق کتاب‌خون! {capabilities}",
            ])
        if any(k in ql for k in thanks) and len(ql) < 20:
            return random.choice(["خواهش می‌کنم! 📚", "قابلی نداشت، موفق باشی توی مطالعه‌ات!"])
        if any(k in ql for k in help_words):
            return capabilities

        if not books:
            return "هنوز کتابی توی کتابخانه نیست تا بتونم چیزی بگم! یکی اضافه کن و دوباره بپرس."

        finished = [b for b in books if b.get("status") == "خوانده شده"]
        reading = [b for b in books if b.get("status") == "در حال مطالعه"]
        unread = [b for b in books if b.get("status") == "نخوانده"]

        # ---- ordered intent checks: keywords -> answer ----
        if any(k in ql for k in ["چند کتاب خوند", "چندتا خوند", "تعداد خوانده"]):
            return random.choice([
                f"تا الان {len(finished)} کتاب رو تموم کرده‌ای.",
                f"{len(finished)} کتاب توی کارنامه‌ات ثبته. 🎉" if finished else "هنوز هیچ کتابی رو تموم نکرده‌ای.",
            ])

        if any(k in ql for k in ["چند کتاب نخوند", "تعداد نخوانده", "چندتا نخوند"]):
            return f"{len(unread)} کتاب هنوز توی صف انتظارته."

        if any(k in ql for k in ["چی بخونم", "چه کتابی بخونم", "پیشنهاد بده", "پیشنهاد کتاب"]):
            pick = self._pick_book_of_the_day()
            return f"پیشنهاد من: «{pick['title']}»" if pick else "چیزی برای پیشنهاد دادن ندارم."

        if any(k in ql for k in ["پرصفحه", "بیشترین صفحه", "طولانی‌ترین"]):
            with_pages = [b for b in books if b.get("pages")]
            if not with_pages:
                return "هیچکدوم از کتاب‌ها تعداد صفحه ثبت‌شده ندارن."
            longest = max(with_pages, key=lambda b: int(b.get("pages") or 0))
            return f"پرصفحه‌ترین کتابت «{longest['title']}» با {longest['pages']} صفحه‌ست."

        if any(k in ql for k in ["مجموع صفحات", "چند صفحه خوند", "کل صفحات"]):
            total_pages = sum(int(b.get("pages") or 0) for b in finished)
            return f"روی هم رفته حدود {total_pages} صفحه از کتاب‌های تمام‌شده خوندی." if total_pages else "هنوز صفحه‌ای برای کتاب‌های تمام‌شده ثبت نشده."

        if any(k in ql for k in ["میانگین امتیاز", "امتیاز کتاب"]):
            rated = [float(b.get("rating") or 0) for b in books if b.get("rating")]
            if not rated:
                return "هنوز به هیچ کتابی امتیاز ندادی."
            avg = sum(rated) / len(rated)
            return f"میانگین امتیازهایی که دادی {avg:.1f} از 5 هست."

        if any(k in ql for k in ["بهترین کتاب", "بالاترین امتیاز", "بیشترین امتیاز"]):
            rated = [b for b in books if b.get("rating")]
            if not rated:
                return "هنوز امتیازی ثبت نشده که بگم کدوم بهترینه."
            best = max(rated, key=lambda b: float(b.get("rating") or 0))
            return f"بر اساس امتیازهای خودت، «{best['title']}» با {best['rating']} از 5 در صدره."

        if any(k in ql for k in ["نویسنده مورد علاقه", "کدوم نویسنده", "پرتکرارترین نویسنده"]):
            authors = [b.get("author") for b in books if b.get("author")]
            if not authors:
                return "برای هیچ کتابی نویسنده ثبت نشده."
            top = max(set(authors), key=authors.count)
            return f"بیشترین کتاب‌هایی که داری از «{top}» هست."

        if any(k in ql for k in ["دسته‌بندی", "موضوع", "ژانر"]):
            cats = [b.get("category") for b in books if b.get("category")]
            if not cats:
                return "برای کتاب‌هات دسته‌بندی ثبت نکردی."
            top = max(set(cats), key=cats.count)
            return f"بیشتر کتاب‌هات توی دسته‌ی «{top}» هستن."

        if any(k in ql for k in ["این هفته", "هفته‌ی"]):
            count = 0
            for b in finished:
                days_ago = self._days_since_shamsi(b.get("end_date"))
                if days_ago is not None and 0 <= days_ago <= 7:
                    count += 1
            return f"این هفته {count} کتاب تموم کردی." if count else "این هفته هنوز کتابی تموم نکردی — وقتشه؟ 👀"

        if any(k in ql for k in ["این ماه"]):
            jy_now, jm_now, _ = self._shamsi_today()
            count = 0
            for b in finished:
                ymd = self._shamsi_ymd(b.get("end_date"))
                if ymd and ymd[0] == jy_now and ymd[1] == jm_now:
                    count += 1
            return f"این ماه {count} کتاب تموم کردی." if count else "این ماه هنوز کتابی تموم نکردی."

        if any(k in ql for k in ["چند کتاب دارم", "تعداد کل", "چندتا کتاب"]):
            return f"در مجموع {len(books)} کتاب توی کتابخانه‌ات ثبت شده."

        if any(k in ql for k in ["در حال خواندن", "دارم چی می‌خونم", "چی دارم می‌خونم"]):
            titles = [b["title"] for b in reading]
            return ("الان داری این‌ها رو می‌خونی: " + "، ".join(titles)) if titles else "الان هیچ کتابی رو «در حال مطالعه» علامت نزدی."

        if any(k in ql for k in ["کتاب تصادفی", "یه کتاب تصادفی", "تصادفی بگو"]):
            pick = random.choice(books)
            return f"این چطوره: «{pick['title']}»" + (f" از {pick['author']}" if pick.get("author") else "")

        if any(k in ql for k in ["چند نویسنده", "تعداد نویسنده"]):
            authors = {b.get("author") for b in books if b.get("author")}
            return f"کتاب‌هات از {len(authors)} نویسنده‌ی مختلف هستن." if authors else "برای هیچ کتابی نویسنده ثبت نشده."

        if any(k in ql for k in ["چند دسته", "چند موضوع", "تعداد دسته"]):
            cats = {b.get("category") for b in books if b.get("category")}
            return f"کتاب‌هات توی {len(cats)} دسته‌بندی مختلف پخش شدن." if cats else "برای کتاب‌هات دسته‌بندی ثبت نکردی."

        if any(k in ql for k in ["امسال چند", "امسال کتاب"]):
            jy_now, _, _ = self._shamsi_today()
            count = 0
            for b in finished:
                ymd = self._shamsi_ymd(b.get("end_date"))
                if ymd and ymd[0] == jy_now:
                    count += 1
            return f"امسال {count} کتاب تموم کردی." if count else "امسال هنوز کتابی تموم نکردی."

        return (
            "این یکی رو بلد نیستم! " + capabilities
        )

    def show_dashboard_page(self):

        self._set_active_nav("dashboard")
        self.content_area.content = self._build_main_content()

        self.page.update()

        # Same reasoning as show_books_page: rebuilding creates an empty
        # table, so re-fetch and repopulate automatically.
        if self.on_update_dashboard:
            self.on_update_dashboard()

        self._maybe_show_reading_reminder()

    def _maybe_show_reading_reminder(self):
        """Settings > اعلان‌ها toggle: once per app session, gently
        remind about books still marked 'در حال مطالعه'."""
        if self._reminder_shown_this_session:
            return
        if not (self.preferences or {}).get("notifications_enabled", True):
            return
        reading = [b for b in self._all_books if b.get("status") == "در حال مطالعه"]
        if not reading:
            return
        self._reminder_shown_this_session = True
        titles = "، ".join(b["title"] for b in reading[:3])
        self.show_success(f"📖 یادآوری: هنوز در حال خواندن «{titles}» هستی — امروز چند صفحه بخون!")



    def show_reports_page(self, books: Optional[List[Dict[str, Any]]] = None):
        """Real reports view: status breakdown, category breakdown, and
        overall stats — built from the same book data as the dashboard."""
        self._set_active_nav("reports")
        books = books or []
        self._reports_books = books
        self.content_area.content = self._build_reports_content(books)
        self.page.update()

    def _build_reports_content(self, books: List[Dict[str, Any]]) -> ft.Container:
        total = len(books)
        statuses = ["خوانده شده", "در حال مطالعه", "نخوانده"]
        status_colors = {"خوانده شده": self.card_colors[1], "در حال مطالعه": self.card_colors[2], "نخوانده": "#9CA3AF"}
        status_counts = {s: len([b for b in books if b.get("status") == s]) for s in statuses}

        categories: Dict[str, int] = {}
        for b in books:
            cat = (b.get("category") or "بدون دسته").strip() or "بدون دسته"
            categories[cat] = categories.get(cat, 0) + 1
        top_categories = sorted(categories.items(), key=lambda kv: kv[1], reverse=True)[:8]

        ratings = [float(b["rating"]) for b in books if b.get("rating")]
        avg_rating = round(sum(ratings) / len(ratings), 1) if ratings else 0
        total_pages = sum(int(b["pages"]) for b in books if b.get("pages"))

        if total == 0:
            return ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Icon(ft.Icons.ANALYTICS_ROUNDED, size=48, color=self.border_subtle),
                        ft.Text("هنوز کتابی ثبت نشده تا گزارشی نمایش داده شود", size=15, color=ft.Colors.GREY_500),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=15,
                ),
                padding=60,
                alignment=ft.Alignment.CENTER,
                expand=True,
            )

        summary_cards = ft.Row(
            controls=[
                self._report_summary_card("تعداد کل کتاب‌ها", str(total), ft.Icons.BOOK_ROUNDED, self.primary_color),
                self._report_summary_card("میانگین امتیاز", f"{avg_rating} / 5", ft.Icons.STAR_ROUNDED, self.card_colors[1]),
                self._report_summary_card("مجموع صفحات", str(total_pages), ft.Icons.LAYERS_ROUNDED, self.accent_color),
            ],
            spacing=15,
        )

        max_status = max(status_counts.values()) if status_counts.values() else 1
        status_bars = ft.Column(
            controls=[
                self._report_bar_row(s, status_counts[s], max_status, status_colors[s])
                for s in statuses
            ],
            spacing=14,
        )

        max_cat = max((c for _, c in top_categories), default=1)
        category_bars = ft.Column(
            controls=[
                self._report_bar_row(cat, count, max_cat, self.primary_color)
                for cat, count in top_categories
            ] or [ft.Text("موضوعی ثبت نشده", size=13, color=ft.Colors.GREY_500)],
            spacing=14,
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    summary_cards,
                    ft.Container(height=20),
                    ft.Row(
                        controls=[
                            self._report_card("وضعیت مطالعه", status_bars),
                            self._report_card("پرکاربردترین موضوعات", category_bars),
                        ],
                        spacing=20,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Container(height=20),
                    self._build_reading_activity_card(books),
                ],
                scroll=ft.ScrollMode.AUTO,
                expand=True,
            ),
            padding=30,
            expand=True,
            bgcolor=self.page_bg,
        )

    def _build_reading_activity_card(self, books: List[Dict[str, Any]]) -> ft.Container:
        """'Books & pages read' breakdown, switchable between daily,
        monthly and yearly grouping via the dropdown. Grouping is based on
        each finished book's end_date (Shamsi YYYY/MM/DD)."""

        self.report_period_dropdown = ft.Dropdown(
            value=self.report_period,
            options=[
                ft.DropdownOption(key="daily", text="روزانه"),
                ft.DropdownOption(key="monthly", text="ماهانه"),
                ft.DropdownOption(key="yearly", text="سالانه"),
            ],
            border_color=self.border_subtle,
            focused_border_color=self.primary_color,
            border_radius=8,
            text_size=13,
            width=140,
            on_select=self._on_report_period_change,
        )

        self.reading_activity_rows_container = ft.Column(
            controls=self._build_reading_activity_rows(books, self.report_period),
            spacing=14,
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("کتاب و صفحات خوانده‌شده", size=16, weight=ft.FontWeight.BOLD, color=self.text_primary),
                            self.report_period_dropdown,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(height=15),
                    self.reading_activity_rows_container,
                ],
            ),
            bgcolor=self.surface_color,
            border_radius=14,
            padding=22,
            shadow=ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK)),
            expand=True,
        )

    def _on_report_period_change(self, e):
        """Swap the reading-activity rows in place when the daily/monthly/
        yearly dropdown changes, without rebuilding the whole reports page."""
        self.report_period = self.report_period_dropdown.value if self.report_period_dropdown else "monthly"
        if self.reading_activity_rows_container is not None:
            self.reading_activity_rows_container.controls = self._build_reading_activity_rows(
                self._reports_books, self.report_period
            )
            self.page.update()

    def _period_key(self, date_str: Optional[str], period: str) -> str:
        """Turn a Shamsi date string ('1405/05/12') into a grouping key for
        the given period: '1405' for yearly, '1405/05' for monthly, or the
        full date for daily. Returns '' if date_str is empty/unparseable."""
        date_str = (date_str or "").strip()
        if not date_str:
            return ""
        parts = date_str.split("/")
        if period == "yearly":
            return parts[0]
        if period == "monthly":
            return "/".join(parts[:2]) if len(parts) >= 2 else parts[0]
        # daily
        return "/".join(parts[:3]) if len(parts) >= 3 else date_str

    def _group_reading_activity(self, books: List[Dict[str, Any]], period: str) -> List[tuple]:
        """Group finished books ('خوانده شده') by their end_date according
        to `period`, summing book count and pages read in each bucket.
        Returns (period_label, {"count": int, "pages": int}) pairs sorted
        most-recent-first."""
        groups: Dict[str, Dict[str, int]] = {}
        for b in books:
            if b.get("status") != "خوانده شده":
                continue
            key = self._period_key(b.get("end_date"), period)
            if not key:
                continue
            g = groups.setdefault(key, {"count": 0, "pages": 0})
            g["count"] += 1
            g["pages"] += int(b["pages"]) if b.get("pages") else 0

        return sorted(groups.items(), key=lambda kv: kv[0], reverse=True)

    def _build_reading_activity_rows(self, books: List[Dict[str, Any]], period: str) -> List[ft.Control]:
        grouped = self._group_reading_activity(books, period)

        if not grouped:
            return [
                ft.Text(
                    "هنوز کتابی با تاریخ پایان مطالعه ثبت نشده",
                    size=13,
                    color=ft.Colors.GREY_500,
                )
            ]

        # Most recent 12 periods only, so the list stays readable instead
        # of growing without bound as the library gets older.
        grouped = grouped[:12]
        max_count = max(stats["count"] for _, stats in grouped) or 1

        rows: List[ft.Control] = []
        for period_key, stats in grouped:
            fraction = stats["count"] / max_count if max_count else 0
            filled_weight = max(int(fraction * 100), 2 if stats["count"] > 0 else 0)
            empty_weight = max(100 - filled_weight, 1)
            rows.append(
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(period_key, size=13, color=ft.Colors.GREY_700),
                                ft.Row(
                                    controls=[
                                        ft.Text(
                                            f"{stats['count']} کتاب",
                                            size=13,
                                            weight=ft.FontWeight.BOLD,
                                            color=self.text_primary,
                                        ),
                                        ft.Text(
                                            f"{stats['pages']} صفحه",
                                            size=13,
                                            color=self.text_secondary,
                                        ),
                                    ],
                                    spacing=10,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Row(
                            controls=[
                                ft.Container(height=10, bgcolor=self.accent_color, border_radius=6, expand=filled_weight),
                                ft.Container(height=10, bgcolor="#EEF0F5", border_radius=6, expand=empty_weight),
                            ],
                            spacing=0,
                        ),
                    ],
                    spacing=6,
                )
            )
        return rows

    def _report_summary_card(self, title: str, value: str, icon, color: str) -> ft.Container:
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Container(
                        content=ft.Icon(icon, size=22, color=color),
                        bgcolor=ft.Colors.with_opacity(0.12, color),
                        border_radius=10,
                        padding=10,
                    ),
                    ft.Column(
                        controls=[
                            ft.Text(title, size=13, color=self.text_secondary),
                            ft.Text(value, size=22, weight=ft.FontWeight.BOLD, color=self.text_primary),
                        ],
                        spacing=2,
                    ),
                ],
                spacing=14,
            ),
            bgcolor=self.surface_color,
            border_radius=14,
            padding=18,
            shadow=ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK)),
            expand=True,
        )

    def _report_card(self, title: str, content: ft.Control) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=16, weight=ft.FontWeight.BOLD, color=self.text_primary),
                    ft.Container(height=15),
                    content,
                ],
            ),
            bgcolor=self.surface_color,
            border_radius=14,
            padding=22,
            shadow=ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK)),
            expand=True,
        )

    def _report_bar_row(self, label: str, count: int, max_count: int, color: str) -> ft.Column:
        fraction = (count / max_count) if max_count else 0
        filled_weight = max(int(fraction * 100), 2 if count > 0 else 0)
        empty_weight = max(100 - filled_weight, 1)
        return ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(label, size=13, color=ft.Colors.GREY_700),
                        ft.Text(str(count), size=13, weight=ft.FontWeight.BOLD, color=self.text_primary),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    controls=[
                        ft.Container(height=10, bgcolor=color, border_radius=6, expand=filled_weight),
                        ft.Container(height=10, bgcolor="#EEF0F5", border_radius=6, expand=empty_weight),
                    ],
                    spacing=0,
                ),
            ],
            spacing=6,
        )
