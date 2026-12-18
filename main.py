import flet as ft
import os
import sys
import random
import traceback
from excel_import import export_excel, import_excel
from datetime import datetime
from openpyxl import Workbook
from ui import BookManagerUI
from api_client import (
    init_db, get_books, add_book, update_book, delete_book, clear_all_books,
    filter_books, get_book_facets, get_duplicate_books,
)
from app_updater import Updater, get_current_version
from database import _get_app_data_dir, save_settings, load_settings
from api_auth_service import auth_service


def main(page: ft.Page):
    try:
        _run_app(page)
    except Exception as exc:
        _log_crash(exc)
        # Show the error directly in the window instead of letting it
        # close silently — this is what you'll see if something breaks.
        page.controls.clear()
        page.add(
            ft.Column(
                controls=[
                    ft.Text("خطا در اجرای برنامه / App crashed", size=20, weight=ft.FontWeight.BOLD, color="red"),
                    ft.Text(str(exc), selectable=True),
                    ft.Text(
                        f"Full details written to: {os.path.join(_get_app_data_dir(), 'error_log.txt')}",
                        selectable=True,
                        size=12,
                    ),
                ],
                scroll=ft.ScrollMode.AUTO,
            )
        )
        page.update()


def _run_app(page: ft.Page):


    # Initialize database
    init_db()

    # Create UI
    ui = BookManagerUI(page)

    # ================= AUTO-UPDATE =================

    updater = Updater()
    ui.app_version = get_current_version()

    def handle_check_update():
        try:
            return updater.check_for_update()
        except Exception as exc:
            ui.show_error(str(exc))
            return None

    ui.on_check_update = handle_check_update

    def handle_download_update(manifest, on_progress):
        try:
            return updater.download_update(manifest, on_progress)
        except Exception as exc:
            ui.show_error(str(exc))
            return None

    ui.on_download_update = handle_download_update

    def handle_install_update(manifest):
        try:
            result = updater.install_update(manifest)
            if result.get("restarted"):
                ui.show_success("در حال نصب... برنامه به‌زودی مجدداً باز می‌شود")
                page.window.destroy()
            else:
                ui.show_success(
                    "نسخه ثبت شد. چون برنامه از سورس اجرا شده (نه فایل exe)، "
                    "جایگزینی خودکار انجام نشد."
                )
        except Exception as exc:
            ui.show_error(str(exc))

    ui.on_install_update = handle_install_update

    def handle_get_update_history():
        try:
            return updater.get_version_history()
        except Exception as exc:
            ui.show_error(str(exc))
            return []

    ui.on_get_update_history = handle_get_update_history

    def handle_get_cached_versions():
        try:
            return updater.get_locally_cached_versions()
        except Exception:
            return []

    ui.on_get_cached_versions = handle_get_cached_versions

    def handle_rollback_update(version):
        try:
            result = updater.rollback_to(version)
            if result.get("restarted"):
                ui.show_success("در حال بازگردانی نسخه قبلی... برنامه به‌زودی مجدداً باز می‌شود")
                page.window.destroy()
        except Exception as exc:
            ui.show_error(str(exc))

    ui.on_rollback_update = handle_rollback_update


    # ================= DATABASE =================

    def update_dashboard(show_errors=True):
        try:
            books = get_books()
        except Exception as exc:
            if show_errors:
                ui.show_error(f"دریافت اطلاعات کتابخانه ناموفق بود: {exc}")
            return False

        ui.update_books_table(books)

        def safe_int(value):
            try:
                return int(value or 0)
            except (TypeError, ValueError, OverflowError):
                return 0

        ui.update_dashboard_stats({
            "total": len(books),
            "read": sum(1 for b in books if b.get("status") == "خوانده شده"),
            "reading": sum(1 for b in books if b.get("status") == "در حال مطالعه"),
            "unread": sum(1 for b in books if b.get("status") == "نخوانده"),
            "pages": sum(safe_int(b.get("pages")) for b in books),
        })
        return True



    _FINISHED_CELEBRATIONS = [
        "🎉 آفرین! یه کتاب دیگه رو تموم کردی!",
        "📚 عالی بود! یکی دیگه به لیست خونده‌شده‌ها اضافه شد!",
        "✨ محشره! همینطوری ادامه بده!",
        "🏆 یک قدم دیگه به سمت کتاب‌خون حرفه‌ای شدن!",
    ]

    def handle_add_book(data):
        try:
            add_book(data)
        except Exception as exc:
            ui.show_error(f"افزودن کتاب ناموفق بود: {exc}")
            return

        if not update_dashboard(show_errors=False):
            ui.show_error("کتاب ذخیره شد، اما تازه‌سازی فهرست انجام نشد. اتصال سرور را بررسی و دوباره تازه‌سازی کنید.")
            return
        if data.get("status") == "خوانده شده":
            ui.show_success(random.choice(_FINISHED_CELEBRATIONS))
        else:
            ui.show_success("کتاب با موفقیت اضافه شد")


    def handle_edit_book(data):
        try:
            update_book(data)
        except Exception as exc:
            ui.show_error(f"ویرایش کتاب ناموفق بود: {exc}")
            return

        if not update_dashboard(show_errors=False):
            ui.show_error("تغییرات ذخیره شد، اما تازه‌سازی فهرست انجام نشد. اتصال سرور را بررسی و دوباره تازه‌سازی کنید.")
            return
        if data.get("status") == "خوانده شده":
            ui.show_success(random.choice(_FINISHED_CELEBRATIONS))
        else:
            ui.show_success("کتاب با موفقیت ویرایش شد")


    def handle_delete_book(book_id):

        try:
            delete_book(book_id)
        except Exception as exc:
            ui.show_error(f"حذف کتاب با خطا مواجه شد: {exc}")
            return

        update_dashboard()

        ui.show_success("کتاب حذف شد")



    # ================= SIDEBAR =================

    def show_dashboard(e):

        _safe_print("Dashboard clicked")

        ui.show_dashboard_page()



    def show_books(e):

        _safe_print("Books clicked")

        ui.show_books_page()



    def show_reports(e):
        _safe_print("Reports clicked")
        try:
            ui.show_reports_page(get_books())
        except Exception as exc:
            ui.show_error(f"بارگذاری گزارش‌ها ناموفق بود: {exc}")

    def show_assistant(e):
        _safe_print("Assistant clicked")
        try:
            ui.update_books_table(get_books())  # refresh ui._all_books cache
            ui.show_assistant_page()
        except Exception as exc:
            ui.show_error(f"بارگذاری دستیار ناموفق بود: {exc}")

    ui.on_show_assistant = show_assistant







    # ================= EXPORT EXCEL ===========


# ================= EXPORT EXCEL ===========
    # ================= CONNECT UI =================


    ui.on_add_book = handle_add_book

    ui.on_edit_book = handle_edit_book

    ui.on_delete_book = handle_delete_book

    ui.on_update_dashboard = update_dashboard

    def handle_refresh(*args):
        if ui.search_field:
            ui.search_field.value = ""
        update_dashboard()

    ui.on_refresh_table = handle_refresh

    def handle_search(query: str):
        try:
            books = get_books()
            q = (query or "").strip().lower()
            if q:
                books = [
                    b for b in books
                    if q in (b.get("title") or "").lower()
                    or q in (b.get("author") or "").lower()
                    or q in (b.get("category") or "").lower()
                ]
            ui.update_books_table(books)
        except Exception as exc:
            ui.show_error(f"جستجو با خطا مواجه شد: {exc}")

    ui.on_search_books = handle_search

    def handle_filter_books(filters: dict):
        try:
            books = filter_books(**{k: v for k, v in filters.items() if v is not None})
        except Exception as exc:
            ui.show_error(f"اعمال فیلتر با خطا مواجه شد: {exc}")
            return
        ui.update_books_table(books)

    ui.on_filter_books = handle_filter_books

    def handle_get_facets():
        try:
            return get_book_facets()
        except Exception:
            return {"categories": [], "statuses": []}

    ui.on_get_facets = handle_get_facets

    def handle_find_duplicates():
        try:
            return get_duplicate_books()
        except Exception as exc:
            ui.show_error(f"بررسی موارد تکراری با خطا مواجه شد: {exc}")
            return []

    ui.on_find_duplicates = handle_find_duplicates


    ui.on_show_dashboard = show_dashboard

    ui.on_show_books = show_books

    ui.on_show_reports = show_reports



    def handle_export_excel(e):
        try:
            path = export_excel("books.xlsx", get_books_fn=get_books)
        except Exception as exc:
            ui.show_error(f"خروجی اکسل ناموفق بود: {exc}")
            return
        ui.show_success(f"فایل اکسل ذخیره شد در: {path}")

    ui.on_export_excel = handle_export_excel

    def show_settings(e):
        ui.show_settings_page()

    ui.on_show_settings = show_settings

    def handle_apply_theme(primary, accent):
        settings = load_settings()
        settings["primary_color"] = primary
        settings["accent_color"] = accent
        save_settings(settings)
        ui.apply_theme(primary, accent)

    ui.on_apply_theme = handle_apply_theme

    def handle_import_excel(filepath):
        try:
            count = import_excel(filepath, add_book_fn=add_book)
            update_dashboard()
            ui.show_success(f"{count} کتاب با موفقیت وارد شد")
        except Exception as exc:
            ui.show_error(f"وارد کردن فایل با خطا مواجه شد: {exc}")

    ui.on_import_excel = handle_import_excel

    def handle_clear_data():
        try:
            clear_all_books()
            update_dashboard()
            ui.show_success("همه‌ی کتاب‌ها حذف شدند")
        except Exception as exc:
            ui.show_error(f"پاک کردن داده‌ها با خطا مواجه شد: {exc}")

    ui.on_clear_data = handle_clear_data

    def handle_change_password(current_password, new_password):
        email = (ui.current_user or {}).get("email")
        if not email:
            ui.show_error("ابتدا وارد حساب کاربری خود شوید")
            return
        try:
            result = auth_service.change_password(email, current_password, new_password)
        except Exception as exc:
            ui.show_error(f"تغییر رمز عبور ناموفق بود: {exc}")
            return
        if result.ok:
            ui.show_success(result.message)
        else:
            ui.show_error(result.message)

    ui.on_change_password = handle_change_password

    def handle_save_preferences(new_prefs):
        settings = load_settings()
        prefs = settings.get("preferences", {})
        prefs.update(new_prefs)
        settings["preferences"] = prefs
        save_settings(settings)
        ui.preferences = prefs

    ui.on_save_preferences = handle_save_preferences

    # Load a previously saved color theme, if any, before first render
    saved = load_settings()
    if saved.get("primary_color"):
        ui.primary_color = saved["primary_color"]
    if saved.get("accent_color"):
        ui.accent_color = saved["accent_color"]
    ui.preferences = saved.get("preferences", {})

    # ================= AUTHENTICATION =================
    # ui.py never talks to auth_service directly — it only calls these
    # callbacks, and only auth_service.py knows how accounts/sessions are
    # actually stored. That keeps the door open to later swapping
    # LocalAuthService for an ApiAuthService (see auth_service.py) that
    # talks to your future FastAPI backend, without changing ui.py.
    #
    # The "logged in" session is a real, random, server-issued session
    # TOKEN (see auth_service.py's sessions table) saved locally in
    # settings.json — never a bare email. A bare email would let anyone
    # who can edit settings.json (or guess/know someone's address) log in
    # as that person; a session token is unguessable and can be
    # invalidated server-side on logout.

    def handle_login(email, password):
        try:
            result = auth_service.login(email, password)
        except Exception as exc:
            ui.show_login_error(f"ارتباط با سرور ناموفق بود: {exc}")
            return
        if result.ok:
            settings = load_settings()
            settings["session_token"] = result.session_token
            settings.pop("session_email", None)  # old insecure scheme, if present
            save_settings(settings)
            ui.show_app_after_auth(result.user)
        else:
            ui.show_login_error(result.message)

    ui.on_login = handle_login

    def handle_signup(email, username, password, confirm):
        try:
            result = auth_service.signup(email, username, password, confirm)
        except Exception as exc:
            ui.show_signup_error(f"ارتباط با سرور ناموفق بود: {exc}")
            return
        if not result.ok:
            ui.show_signup_error(result.message)
            return
        # Signup creates an active account. Sign in immediately and persist
        # the server-issued session token just like the normal login flow.
        try:
            login_result = auth_service.login(email, password)
        except Exception as exc:
            ui.show_login_error(f"حساب ساخته شد؛ ورود ناموفق بود: {exc}")
            return
        if login_result.ok:
            settings = load_settings()
            settings["session_token"] = login_result.session_token
            settings.pop("session_email", None)
            save_settings(settings)
            ui.show_app_after_auth(login_result.user)
        else:
            ui.show_login_error(login_result.message)

    ui.on_signup = handle_signup

    def handle_logout():
        settings = load_settings()
        token = settings.get("session_token")
        if token:
            try:
                auth_service.logout(token)
            except Exception:
                pass  # best-effort server-side invalidation; local logout still proceeds
        settings["session_token"] = None
        save_settings(settings)
        ui.current_user = None
        ui.show_login_screen()

    ui.on_logout = handle_logout

    def check_session():
        settings = load_settings()
        token = settings.get("session_token")
        if not token:
            return None
        try:
            return auth_service.get_user_by_session(token)
        except Exception:
            return None

    ui.on_check_session = check_session

    def check_onboarding_seen() -> bool:
        return bool(load_settings().get("onboarding_seen"))

    ui.on_check_onboarding_seen = check_onboarding_seen

    def mark_onboarding_seen():
        settings = load_settings()
        settings["onboarding_seen"] = True
        save_settings(settings)

    ui.on_mark_onboarding_seen = mark_onboarding_seen


    # Start app

    ui.initialize()



def _log_crash(exc: BaseException):
    """Write the full traceback to error_log.txt in the app data folder.
    Also print it, in case the app was launched from a terminal that
    stays open. Printing is best-effort: a windowed build has no console
    attached, so stdout may be None or unusable there."""
    try:
        log_path = os.path.join(_get_app_data_dir(), "error_log.txt")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n----- {datetime.now()} -----\n")
            traceback.print_exception(type(exc), exc, exc.__traceback__, file=f)
        _safe_print(f"An error occurred. Details were written to: {log_path}")
    except Exception:
        pass  # logging itself must never crash the crash-handler
    try:
        traceback.print_exception(type(exc), exc, exc.__traceback__)
    except Exception:
        pass


def _safe_print(*args, **kwargs):
    """print() that never raises, even with no console attached (windowed
    builds can have sys.stdout as None or a closed/invalid stream)."""
    try:
        print(*args, **kwargs)
    except Exception:
        pass


if __name__ == "__main__":
    try:
        ft.run(main, view=ft.AppView.FLET_APP)
    except BaseException as exc:
        _log_crash(exc)
        # Only prompt-and-wait if there's an actual interactive console to
        # read from (run.bat / a terminal). A windowed exe build has no
        # console attached, and calling input() there would itself raise
        # an error instead of pausing — the crash is already written to
        # error_log.txt for that case, which is enough.
        try:
            if sys.stdin is not None and sys.stdin.isatty():
                input("The app crashed. Press Enter to close this window...")
        except Exception:
            pass
