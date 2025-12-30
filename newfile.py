import json
import os
import time
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup

DATA_FILE = "clients.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"clients": [], "trash": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class ClientRow(Button):
    def __init__(self, client, home, **kwargs):
        super().__init__(**kwargs)
        self.client = client
        self.home = home
        self.text = ("⭐ " if client.get("favorite") else "") + client["name"]
        self.size_hint_y = None
        self.height = 50
        self._long = False
        self.bind(on_press=self.start_press, on_release=self.end_press)

    def start_press(self, *a):
        self._long = False
        Clock.schedule_once(self.long_press, 1)

    def long_press(self, dt):
        self._long = True
        self.home.open_menu(self.client)

    def end_press(self, *a):
        Clock.unschedule(self.long_press)
        if not self._long:
            self.home.open_client(self.client)


class HomeScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.mode = "all"

        root = BoxLayout(orientation="vertical")

        # Top Navigation
        nav = BoxLayout(size_hint_y=None, height=45)
        for name, mode in [
            ("All", "all"),
            ("Favorites", "fav"),
            ("Trash", "trash"),
        ]:
            nav.add_widget(Button(text=name, on_release=lambda x, m=mode: self.set_mode(m)))
        root.add_widget(nav)

        # Add Client Button
        root.add_widget(Button(text="+ Add Client", size_hint_y=None, height=45,
                               on_release=lambda x: self.add_client_popup()))

        self.list_box = BoxLayout(orientation="vertical", size_hint_y=None)
        self.list_box.bind(minimum_height=self.list_box.setter("height"))

        scroll = ScrollView()
        scroll.add_widget(self.list_box)
        root.add_widget(scroll)

        self.add_widget(root)

    def set_mode(self, mode):
        self.mode = mode
        self.refresh()

    def on_pre_enter(self):
        self.refresh()

    def refresh(self):
        self.list_box.clear_widgets()
        data = load_data()

        if self.mode == "all":
            items = data["clients"]
        elif self.mode == "fav":
            items = [c for c in data["clients"] if c.get("favorite")]
        else:
            items = data["trash"]

        for c in items:
            self.list_box.add_widget(ClientRow(c, self))

    def add_client_popup(self):
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        fields = {}

        for f in ["name", "phone", "email", "address", "business", "note"]:
            t = TextInput(hint_text=f.capitalize(), multiline=(f == "note"))
            fields[f] = t
            box.add_widget(t)

        def save_client(x):
            data = load_data()
            data["clients"].append({
                "id": time.time(),
                "favorite": False,
                **{k: v.text for k, v in fields.items()}
            })
            save_data(data)
            pop.dismiss()
            self.refresh()

        box.add_widget(Button(text="Save Client", on_release=save_client))
        pop = Popup(title="Add Client", content=box, size_hint=(0.9, 0.9))
        pop.open()

    def open_client(self, client):
        self.manager.get_screen("detail").client = client
        self.manager.current = "detail"

    def open_menu(self, client):
        data = load_data()
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)

        if self.mode != "trash":
            if client.get("favorite"):
                def unfav(x):
                    for c in data["clients"]:
                        if c["id"] == client["id"]:
                            c["favorite"] = False
                    save_data(data)
                    pop.dismiss()
                    self.refresh()
                box.add_widget(Button(text="❌ Remove from Favorites", on_release=unfav))
            else:
                def fav(x):
                    for c in data["clients"]:
                        if c["id"] == client["id"]:
                            c["favorite"] = True
                    save_data(data)
                    pop.dismiss()
                    self.refresh()
                box.add_widget(Button(text="⭐ Add to Favorites", on_release=fav))

            def trash(x):
                data["clients"] = [c for c in data["clients"] if c["id"] != client["id"]]
                data["trash"].append(client)
                save_data(data)
                pop.dismiss()
                self.refresh()
            box.add_widget(Button(text="🗑 Move to Trash", on_release=trash))

        else:
            def restore(x):
                data["trash"] = [c for c in data["trash"] if c["id"] != client["id"]]
                data["clients"].append(client)
                save_data(data)
                pop.dismiss()
                self.refresh()

            def delete(x):
                data["trash"] = [c for c in data["trash"] if c["id"] != client["id"]]
                save_data(data)
                pop.dismiss()
                self.refresh()

            box.add_widget(Button(text="🔄 Restore", on_release=restore))
            box.add_widget(Button(text="❌ Delete Permanently", on_release=delete))

        pop = Popup(title="Options", content=box, size_hint=(0.7, 0.5))
        pop.open()


class DetailScreen(Screen):
    client = None

    def __init__(self, **kw):
        super().__init__(**kw)
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        self.info = Label(halign="left", valign="top")
        self.info.bind(size=self.info.setter("text_size"))
        box.add_widget(self.info)
        box.add_widget(Button(text="Back", on_release=lambda x: self.go_back()))
        self.add_widget(box)

    def on_pre_enter(self):
        c = self.client
        self.info.text = (
            f"Name: {c['name']}\n\n"
            f"Phone: {c['phone']}\n"
            f"Email: {c['email']}\n"
            f"Address: {c['address']}\n"
            f"Business: {c['business']}\n\n"
            f"Note:\n{c['note']}"
        )

    def go_back(self):
        self.manager.current = "home"


class ClientApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(DetailScreen(name="detail"))
        return sm


if __name__ == "__main__":
    ClientApp().run()