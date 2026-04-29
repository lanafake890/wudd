import requests
import os
import json
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.clock import Clock, mainthread
from kivy.core.window import Window
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Ellipse
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from jnius import autoclass
from plyer import notification

# -----------------------------
# الألوان الرسمية
# -----------------------------
COLOR_BG = (20/255, 54/255, 109/255, 1)      # #14366D
COLOR_LIGHT = (183/255, 195/255, 232/255, 1) # #B7C3E8

Window.clearcolor = COLOR_BG

SERVER = "https://skyla-unsyringed-unmaternally.ngrok-free.dev"

DATA_DIR = "data"
CACHE_FILE = os.path.join(DATA_DIR, "messages_cache.json")
PENDING_LIKES = os.path.join(DATA_DIR, "pending_likes.json")
USER_FILE = os.path.join(DATA_DIR, "user.json")

# -----------------------------
# إنشاء الملفات
# -----------------------------
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

if not os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

if not os.path.exists(PENDING_LIKES):
    with open(PENDING_LIKES, "w", encoding="utf-8") as f:
        json.dump([], f)

if not os.path.exists(USER_FILE):
    with open(USER_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f)

# -----------------------------
# دوال التخزين
# -----------------------------
def load_user():
    try:
        with open(USER_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("name")
    except:
        return None

def save_user(name):
    with open(USER_FILE, "w", encoding="utf-8") as f:
        json.dump({"name": name}, f, ensure_ascii=False, indent=2)

def load_cache():
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_cache(messages):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)

def load_pending_likes():
    try:
        with open(PENDING_LIKES, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_pending_likes(data):
    with open(PENDING_LIKES, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# -----------------------------
# شاشة تسجيل الدخول
# -----------------------------
class LoginPage(BoxLayout):
    def __init__(self, on_login, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.on_login = on_login

        # خلفية
        with self.canvas.before:
            Color(*COLOR_BG)
            self.bg = Rectangle()
        self.bind(size=self.update_bg, pos=self.update_bg)

        # Scroll
        scroll = ScrollView(size_hint=(1, 1))
        container = BoxLayout(
            orientation="vertical",
            padding=dp(40),
            spacing=dp(30),
            size_hint_y=None
        )
        container.bind(minimum_height=container.setter("height"))

        # اللوجو
        from kivy.uix.image import Image
        logo_image = Image(
            source="logo.png",
            size_hint=(1, None),
            size=(dp(200), dp(200)),
            allow_stretch=True,
            keep_ratio=True
        )

        # عنوان Login
        title = Label(
            text="Login",
            font_size=dp(50),
            color=COLOR_LIGHT,
            size_hint_y=None,
            height=dp(20)
        )

        # صندوق اللوجو + Login
        logo_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(190),
            spacing=dp(10)
        )
        logo_box.add_widget(logo_image)
        logo_box.add_widget(title)

        # Subtitle
        subtitle = Label(
            text="Enter your name to continue >>",
            font_size=dp(20),
            color=(1, 1, 1, 1),
            size_hint_y=None,
            height=dp(40)
        )

        # TextInput
        self.name_input = TextInput(
            hint_text="Your name",
            multiline=False,
            font_size=dp(22),
            size_hint_y=None,
            height=dp(60),
            background_color=(1, 1, 1, 0.15),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(1, 1, 1, 1),
            padding=[dp(15), dp(15)],
        )

        # زر Continue
        continue_btn = Button(
            text="Continue",
            font_size=dp(24),
            size_hint_y=None,
            height=dp(60),
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1)
        )
        continue_btn.bind(on_press=self.save_and_continue)

        # ظل الزر
        with continue_btn.canvas.before:
            Color(*COLOR_LIGHT)
            self.shadow = Rectangle(size=continue_btn.size, pos=(continue_btn.x, continue_btn.y - dp(4)))
        continue_btn.bind(pos=self.update_shadow, size=self.update_shadow)

        # خلفية الزر
        with continue_btn.canvas.after:
            Color(0, 0, 0, 0.25)
            self.btn_bg = Rectangle(size=continue_btn.size, pos=continue_btn.pos)
        continue_btn.bind(pos=self.update_btn_bg, size=self.update_btn_bg)

        # إضافة العناصر
        container.add_widget(logo_box)
        container.add_widget(subtitle)
        container.add_widget(self.name_input)
        container.add_widget(continue_btn)

        scroll.add_widget(container)
        self.add_widget(scroll)

    def update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    def update_shadow(self, instance, *args):
        self.shadow.pos = (instance.x, instance.y - dp(4))
        self.shadow.size = instance.size

    def update_btn_bg(self, instance, *args):
        self.btn_bg.pos = instance.pos
        self.btn_bg.size = instance.size

    def save_and_continue(self, *args):
        name = self.name_input.text.strip()
        if name:
            save_user(name)
            try:
                import requests
                requests.post(f"{SERVER}/add_user", json={"username": name})
            except:
                pass

            self.on_login()

# -----------------------------
# صفحة الحساب
# -----------------------------

class AccountPage(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=dp(40), spacing=dp(30), **kwargs)

        # --- صندوق كلمة Account ---
        self.account_title_box = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(80),
            padding=[dp(20), dp(20), dp(20), dp(20)]
        )

        with self.account_title_box.canvas.before:
            Color(1, 1, 1, 0.15)
            self.account_title_bg = RoundedRectangle(
                size=self.account_title_box.size,
                pos=self.account_title_box.pos,
                radius=[dp(15)]
            )
        self.account_title_box.bind(size=self.update_title_bg, pos=self.update_title_bg)

        account_title_label = Label(
            text="Account",
            font_size=dp(28),
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle"
        )
        account_title_label.bind(size=account_title_label.setter("text_size"))
        self.account_title_box.add_widget(account_title_label)

        # --- صندوق اسم المستخدم ---
        self.user_box = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(80),
            padding=[dp(20), dp(20), dp(20), dp(20)]
        )

        with self.user_box.canvas.before:
            Color(1, 1, 1, 0.15)
            self.user_bg = RoundedRectangle(
                size=self.user_box.size,
                pos=self.user_box.pos,
                radius=[dp(15)]
            )
        self.user_box.bind(size=self.update_user_bg, pos=self.update_user_bg)

        self.user_label = Label(
            text="",
            font_size=dp(24),
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle"
        )
        self.user_label.bind(size=self.user_label.setter("text_size"))
        self.user_box.add_widget(self.user_label)

        # إضافة الصندوقين للصفحة
        self.add_widget(self.account_title_box)
        self.add_widget(self.user_box)

        self.refresh_user()

    def update_title_bg(self, instance, *args):
        self.account_title_bg.size = instance.size
        self.account_title_bg.pos = instance.pos

    def update_user_bg(self, instance, *args):
        self.user_bg.size = instance.size
        self.user_bg.pos = instance.pos

    def refresh_user(self):
        name = load_user()
        if name:
            self.user_label.text = name
        else:
            self.user_label.text = "No username set"

# -----------------------------
# بطاقة الرسالة
# -----------------------------
class MessageCard(BoxLayout):
    def __init__(self, msg_id, text, time, liked, **kwargs):
        super().__init__(
            orientation="horizontal",
            padding=[dp(20), dp(12), dp(20), dp(12)],
            spacing=dp(12),
            size_hint_y=None,
            **kwargs
        )

        self.msg_id = msg_id
        self.liked = liked

        # خلفية البطاقة (ناعمة + زوايا دائرية)
        with self.canvas.before:
            Color(16/255, 44/255, 90/255, 1)
            self.rect = RoundedRectangle(radius=[dp(18)])
        self.bind(pos=self.update_rect, size=self.update_rect)

        # صندوق النصوص
        text_box = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None
        )
        text_box.bind(minimum_height=text_box.setter("height"))

        # ⭐ نص الرسالة بستايل بايثون
        msg_label = Label(
            text=text,
            font_name = "NotoSans-Bold.ttf",
            markup=True,
            font_size=dp(18),
            color=(1, 1, 1, 1),
            halign="left",
            valign="top",
            size_hint_y=None,
            text_size=(self.width - dp(120), None)
        )
        msg_label.bind(
            size = lambda instance, value: setattr(instance, "text_size", (instance.width, None)),
            texture_size=lambda instance, value: setattr(instance, "height", instance.texture_size[1])
        )

        # الوقت
        time_label = Label(
            text=time,
            font_size=dp(14),
            color=COLOR_LIGHT,
            size_hint_y=None,
            height=dp(22)
        )

        text_box.add_widget(msg_label)
        text_box.add_widget(time_label)

        # زر القلب
        from kivy.uix.image import Image
        self.like_btn = Image(
            source="redHeart.png" if liked else "whiteHeart.png",
            size_hint=(None, None),
            size=(dp(42), dp(42))
        )
        self.like_btn.bind(on_touch_down=self.on_like_touch)

        self.add_widget(text_box)
        self.add_widget(self.like_btn)

    def on_like_touch(self, instance, touch):
        if instance.collide_point(*touch.pos):
            threading.Thread(target=self.try_like).start()
            return True
        return False

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

    def thread_like(self, *args):
        threading.Thread(target=self.try_like).start()

    def try_like(self):
        try:
            like_value = not self.liked

            r = requests.post(f"{SERVER}/like_message", json={
                "id": self.msg_id,
                "user": load_user(),
                "like": like_value
            })

            if r.status_code == 200:
                self.liked = like_value
                self.update_like_color()

        except:
            pass

    @mainthread
    def update_like_color(self):
        self.like_btn.source = "redHeart.png" if self.liked else "whiteHeart.png"

# -----------------------------
# صفحة الرسائل
# -----------------------------
class MessagesPage(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(10), padding=dp(10), **kwargs)

        self.scroll = ScrollView()
        self.messages_layout = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(10)
        )
        self.messages_layout.bind(minimum_height=self.messages_layout.setter("height"))
        self.scroll.add_widget(self.messages_layout)

        self.add_widget(self.scroll)

        Clock.schedule_interval(lambda dt: threading.Thread(target=self.load_messages).start(), 3)
        Clock.schedule_interval(lambda dt: threading.Thread(target=self.check_user_status).start(), 3)
        threading.Thread(target=self.load_messages).start()

    @mainthread
    def logout_user(self):
        save_user("")
        from kivy.app import App
        App.get_running_app().root_window.clear_widgets()
        App.get_running_app().root_window.add_widget(LoginPage(App.get_running_app().start_app))

    def check_user_status(self):
        try:
            username = load_user()
            if not username:
                return
            r = requests.post(f"{SERVER}/check_user", json={"username": username})
            exists = r.json().get("exists", True)

            if not exists:
                self.logout_user()
        except:
            pass

    @mainthread
    def update_ui(self, messages):
        self.messages_layout.clear_widgets()
        username = load_user()

        for m in messages:
            likes_list = m.get("likes", [])
            liked = username in likes_list

            card = MessageCard(
                m["id"],
                m["text"],
                m["time"],
                liked
            )
            self.messages_layout.add_widget(card)

    def load_messages(self):
        try:
            r = requests.get(f"{SERVER}/get_messages")
            messages = r.json().get("messages", [])
            save_cache(messages)
        except:
            messages = load_cache()

        self.update_ui(messages)

# -----------------------------
# Main UI + Navigation
# -----------------------------
class MainUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        # -----------------------------
        # App Bar
        # -----------------------------
        appbar = BoxLayout(
            size_hint_y=None,
            height=dp(70),
            padding=[dp(20), dp(10)],
            spacing=dp(15),
            orientation="horizontal"
        )

        from kivy.uix.image import Image
        logo_image = Image(
            source="logo.png",
            size_hint=(None, None),
            size=(dp(60), dp(60)),
            allow_stretch=True,
            keep_ratio=True
        )

        title_label = Label(
            text="wudd",
            font_size=dp(32),
            font_name = "NotoSans-Bold.ttf",
            color=(1, 1, 1, 1),
            halign="left",
            valign="middle"
        )
        title_label.bind(size=title_label.setter("text_size"))

        appbar.add_widget(logo_image)
        appbar.add_widget(title_label)

        self.add_widget(appbar)

        # -----------------------------
        # Page Area
        # -----------------------------
        self.page_area = BoxLayout()
        self.add_widget(self.page_area)

        self.messages_page = MessagesPage()
        self.account_page = AccountPage()

        self.show_messages()

        # -----------------------------
        # Navbar
        # -----------------------------
        navbar = BoxLayout(
            size_hint_y=None,
            height=dp(70),
            padding=dp(10),
            spacing=dp(40)
        )

        btn_messages = Button(
            text="Messages",
            font_size=dp(22),
            font_name = "NotoSans-Bold.ttf",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1)
        )

        btn_profile = Button(
            text="Account",
            font_size=dp(22),
            font_name = "NotoSans-Bold.ttf",
            background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1)
        )

        btn_messages.bind(on_press=lambda x: self.show_messages())
        btn_profile.bind(on_press=lambda x: self.show_account())

        navbar.add_widget(btn_messages)
        navbar.add_widget(btn_profile)

        self.add_widget(navbar)

    def show_messages(self):
        self.page_area.clear_widgets()
        self.page_area.add_widget(self.messages_page)

    def show_account(self):
        self.page_area.clear_widgets()
        self.account_page.refresh_user()
        self.page_area.add_widget(self.account_page)

# -----------------------------
# التطبيق الرئيسي
# -----------------------------
class MyApp(App):
    def build(self):
        if not load_user():
            return LoginPage(self.start_app)
        return MainUI()

    def start_app(self):
        self.root_window.clear_widgets()
        self.root_window.add_widget(MainUI())

    def on_start(self):
    # Create notification channel for Android 8+
        try:
            from jnius import autoclass

            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            NotificationManager = autoclass("android.app.NotificationManager")
            NotificationChannel = autoclass("android.app.NotificationChannel")

            activity = PythonActivity.mActivity
            channel_id = "wudd_channel"
            channel_name = "Wudd Notifications"
            importance = NotificationManager.IMPORTANCE_HIGH

            channel = NotificationChannel(channel_id, channel_name, importance)
            manager = activity.getSystemService(NotificationManager)
            manager.createNotificationChannel(channel)

            print("Notification channel created")

        except Exception as e:
            print("CHANNEL ERROR:", e)

        # Get FCM token
        try:
            FirebaseMessaging = autoclass("com.google.firebase.messaging.FirebaseMessaging")
            Task = FirebaseMessaging.getInstance().getToken()

            OnCompleteListener = autoclass("com.google.android.gms.tasks.OnCompleteListener")

            class TokenListener(OnCompleteListener):
                def onComplete(self, task):
                    if task.isSuccessful():
                        token = task.getResult()
                        print("FCM TOKEN:", token)

                        # Send token to server
                        try:
                            import requests
                            requests.post(f"{SERVER}/save_token", json={
                                "token": token
                            })
                        except Exception as e:
                            print("SEND TOKEN ERROR:", e)

            Task.addOnCompleteListener(TokenListener())

        except Exception as e:
            print("FCM ERROR:", e)


if __name__ == "__main__":
    MyApp().run()
