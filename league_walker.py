#WINDOWS PROGRAM - DO NOT /usr/bin/python3 this Windows program only windows 10 windows 11 64 bit operational system
import time, threading, subprocess, sys
import urllib3
 
try:
    import requests
    from pynput import keyboard
    from pynput.mouse import Button, Controller as logitech2
    from pynput.keyboard import Controller as Corsair2
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "pynput", "requests"])
    import requests
    from pynput import keyboard
    from pynput.mouse import Button, Controller as logitech2
    from pynput.keyboard import Controller as Corsair2
 
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
 
class AUTOMOMENT:
    def __init__(self):
        self.active = False
        self.running = True
        self.mouse = logitech2()
        self.corsair = Corsair2()
        self.lol = "https://127.0.0.1:2999/liveclientdata/activeplayer"
        self.ATTACKSPEED = 0.625
        self.attack_slow = 1 / self.ATTACKSPEED
        self.five = 0.33
        self.connected = False
        self.last_attack = 0
        self.space_pressed = False
 
    #Recieve information of local lol client
    def get_league_stats(self):
        while self.running:
            try:
                r = requests.get(self.lol, verify=False, timeout=1.5)
                if r.status_code == 200:
                    data = r.json()
                    stats = data.get("championStats", {})
                    new_as = stats.get("attackSpeed", self.ATTACKSPEED)
                    if abs(new_as - self.ATTACKSPEED) > 0.005:
                        self.ATTACKSPEED = new_as
                        self.attack_slow = 1 / max(self.ATTACKSPEED, 0.1)
                        if not self.connected:
                            print("League attachment completed")
                        print(f"Attack speed: {self.ATTACKSPEED:.3f} | Orbwalker delay: {self.attack_slow:.3f}s")
                        self.connected = True
            except requests.exceptions.RequestException:
                if self.connected:
                    print("do not connected League")
                self.connected = False
            except Exception as e:
                print("Error in get_league_stats:", e)
            time.sleep(1)
 
    #Corsair Gaming Keyboard
    def press_attack(self):
        try:
            self.corsair.press('x')
            self.corsair.release('x')
        except Exception as e:
            print("Corsair Error")
 
    #Logitech G502 Series
    def right_click(self):
        try:
            self.mouse.click(Button.right, 1)
        except Exception as e:
            print("not working")
 
    #Prediction
    def orbwalk(self):
        min_windup = 0.15  #Repair the affected Caitlyn / Ashe / Twitch automatic canceling
        while self.running:
            try:
                if self.active:
                    now = time.time()
                    min_delay = self.attack_slow * 0.95
                    if now - self.last_attack < min_delay:
                        time.sleep(0.003)
                        continue
 
                    self.last_attack = now
                    self.press_attack()
 
                    windup = max(min_windup, self.attack_slow * self.five)
                    post_delay = max(0.03, self.attack_slow * 0.05)
 
                    time.sleep(windup)
                    self.right_click()
                    remaining = max(0.03, self.attack_slow - windup + post_delay)
                    time.sleep(remaining)
                else:
                    time.sleep(0.005)
            except Exception as e:
                print("Problems in orbwalk:", e)
                time.sleep(0.05)
 
    #Corsair Keyboard
    def on_press(self, key):
        try:
            if key == keyboard.Key.space:
                self.space_pressed = True
                self.active = True
                print("You hold the spacebar to attack ingame right now and you can quit the program on F6 key")
            elif key == keyboard.Key.f6:
                print("You press F6 now program has closee")
                self.running = False
        except Exception as e:
            print("Fault", e)
 
    def on_release(self, key):
        try:
            if key == keyboard.Key.space:
                self.space_pressed = False
                self.active = False
                print("Inactive press spacebar for actived")
        except Exception as e:
            print("Error", e)
 
    def keep_alive(self):
        while self.running:
            if not threading.main_thread().is_alive():
                self.running = False
                break
            time.sleep(2)
 
    #Main Screen - Thank you for use my program because that means some to me :)"
    def start(self):
        print("Hi all valued user")
        print("LEAGUE OF LEGEND SAFE ORBWALKER")
        print("Python version - Limited Feature")
        print("High optimized rate")
        print("Close the program on F6 button")
        print("REQUIRE TO PUT THE PLAYER ATTACK MOVE BUTTON: X")
        print("INGAME SETTINGS AND ENSURE SPACEBAR CLEAR FROM DIFFERENT USES")
 
        threading.Thread(target=self.get_league_stats, daemon=True).start()
        threading.Thread(target=self.orbwalk, daemon=True).start()
        threading.Thread(target=self.keep_alive, daemon=True).start()
 
        listener = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
        listener.daemon = True
        listener.start()
 
        try:
            while self.running:
                time.sleep(0.5)
        except KeyboardInterrupt:
            self.running = False
 
if __name__ == "__main__":
    orb = AUTOMOMENT()
    orb.start()
    input("Program ended you can again run")