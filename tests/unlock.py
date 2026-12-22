#!/usr/bin/python3
"""usage: tests/unlock.py [case], runs screen-off-fingerprint against fake system services on a private bus"""

import os
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

from gi.repository import Gio, GLib

PROGRAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../screen-off-fingerprint")
SESSION = "/org/freedesktop/login1/session/_32"
READER = "/net/reactivated/Fprint/Device/0"
XML = Gio.DBusNodeInfo.new_for_xml("""<node>
<interface name="org.freedesktop.login1.Manager">
  <method name="GetSession"><arg type="s" direction="in"/><arg type="o" direction="out"/></method>
  <signal name="PrepareForSleep"><arg type="b"/></signal>
  <property name="PreparingForSleep" type="b" access="read"/>
</interface>
<interface name="org.freedesktop.login1.Session">
  <method name="Lock"/>
  <method name="Unlock"/>
  <property name="LockedHint" type="b" access="read"/>
  <property name="Active" type="b" access="read"/>
</interface>
<interface name="net.reactivated.Fprint.Manager">
  <method name="GetDefaultDevice"><arg type="o" direction="out"/></method>
</interface>
<interface name="net.reactivated.Fprint.Device">
  <method name="Claim"><arg type="s" direction="in"/></method>
  <method name="Release"/>
  <method name="VerifyStart"><arg type="s" direction="in"/></method>
  <method name="VerifyStop"/>
  <signal name="VerifyStatus"><arg type="s"/><arg type="b"/></signal>
</interface>
<interface name="org.freedesktop.Notifications">
  <method name="Notify">
    <arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/>
    <arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="as" direction="in"/>
    <arg type="a{sv}" direction="in"/><arg type="i" direction="in"/><arg type="u" direction="out"/>
  </method>
  <method name="CloseNotification"><arg type="u" direction="in"/></method>
</interface>
</node>""")
CASES = {}


def case(**login):
    """the arguments change the session before the program starts"""
    def add(test):
        CASES[test.__name__] = test, login
        return test
    return add


def until(test, seconds=6):
    context = GLib.MainContext.default()
    end = time.monotonic() + seconds
    while not test():
        if time.monotonic() > end:
            return False
        context.iteration(False) or time.sleep(0.005)
    return True


def settle(seconds):
    until(lambda: False, seconds)


class Service:
    """a connection to the private bus that plays a system service"""

    def __init__(self, address):
        flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
        self.connection = Gio.DBusConnection.new_for_address_sync(address, flags, None, None)

    def ask_bus(self, method, body=None):
        name = "org.freedesktop.DBus"
        return self.connection.call_sync(name, "/org/freedesktop/DBus", name, method, body, None, Gio.DBusCallFlags.NONE, -1, None).unpack()

    def own(self, name):
        do_not_queue = 4
        self.ask_bus("RequestName", GLib.Variant("(su)", (name, do_not_queue)))

    def export(self, path, interface, call, get=None):
        self.connection.register_object(path, XML.lookup_interface(interface), call, get, None)

    def emit(self, path, interface, signal_name, body):
        self.connection.emit_signal(None, path, interface, signal_name, body)


class Logind(Service):
    def __init__(self, address):
        super().__init__(address)
        self.state = {"LockedHint": False, "Active": True, "PreparingForSleep": False}
        self.asked = False
        self.unlocks = 0
        self.ignore = False
        self.refuse = False
        self.export("/org/freedesktop/login1", "org.freedesktop.login1.Manager", self.on_call, self.on_get)
        self.export(SESSION, "org.freedesktop.login1.Session", self.on_call, self.on_get)
        self.own("org.freedesktop.login1")

    def on_get(self, _connection, _sender, _path, _interface, name):
        self.asked = True
        return GLib.Variant("b", self.state[name])

    def on_call(self, _connection, _sender, _path, _interface, method, args, invocation):
        if method == "GetSession":
            assert args.unpack() == ("auto",)
            invocation.return_value(GLib.Variant("(o)", (SESSION,)))
        elif method == "Lock":
            invocation.return_value(None)
            self.set(LockedHint=True)
        else:
            self.unlocks += 1
            if self.refuse:
                invocation.return_dbus_error("org.freedesktop.DBus.Error.AccessDenied", "refused")
                return
            invocation.return_value(None)
            if not self.ignore:
                self.set(LockedHint=False)

    def set(self, **changed):
        self.state.update(changed)
        values = {name: GLib.Variant("b", value) for name, value in changed.items()}
        self.emit(SESSION, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                  GLib.Variant("(sa{sv}as)", ("org.freedesktop.login1.Session", values, [])))

    def sleep(self, state):
        self.state["PreparingForSleep"] = state
        self.emit("/org/freedesktop/login1", "org.freedesktop.login1.Manager", "PrepareForSleep", GLib.Variant("(b)", (state,)))


class Fprintd(Service):
    def __init__(self, address):
        super().__init__(address)
        self.owner = None
        self.waiting = False
        self.claims = 0
        self.errors = {}
        self.result_on_claim = None
        self.result_on_start = None
        self.export("/net/reactivated/Fprint/Manager", "net.reactivated.Fprint.Manager", self.on_call)
        self.export(READER, "net.reactivated.Fprint.Device", self.on_call)
        self.own("net.reactivated.Fprint")

    def on_call(self, _connection, sender, _path, _interface, method, args, invocation):
        self.claims += method == "Claim" and not self.owner
        error = self.errors.get(method)
        if not error and method == "Claim" and self.owner:
            error = "AlreadyInUse"
        if not error and method not in ("GetDefaultDevice", "Claim") and self.owner != sender:
            error = "ClaimDevice"
        if error:
            invocation.return_dbus_error("net.reactivated.Fprint.Error." + error, "refused")
        elif method == "GetDefaultDevice":
            invocation.return_value(GLib.Variant("(o)", (READER,)))
        elif method == "Claim":
            assert args.unpack() == ("",)
            self.owner = sender
            if self.result_on_claim:
                self.result(self.result_on_claim)
            invocation.return_value(None)
        elif method == "VerifyStart":
            assert args.unpack() == ("any",) and not self.waiting
            self.waiting = True
            invocation.return_value(None)
            if self.result_on_start:
                self.result(self.result_on_start)
        elif method == "VerifyStop":
            self.waiting = False
            invocation.return_value(None)
        else:
            assert not self.waiting
            self.owner = None
            invocation.return_value(None)

    def result(self, name, done=True):
        self.emit(READER, "net.reactivated.Fprint.Device", "VerifyStatus", GLib.Variant("(sb)", (name, done)))


class Desktop(Service):
    def __init__(self, address):
        super().__init__(address)
        self.sent = 0
        self.shown = {}
        self.refuse = False
        self.export("/org/freedesktop/Notifications", "org.freedesktop.Notifications", self.on_call)
        self.own("org.freedesktop.Notifications")

    def on_call(self, _connection, _sender, _path, _interface, method, args, invocation):
        if self.refuse:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.Failed", "refused")
        elif method == "Notify":
            self.sent += 1
            self.shown[self.sent] = args.unpack()[3]
            invocation.return_value(GLib.Variant("(u)", (self.sent,)))
        else:
            self.shown.pop(args.unpack()[0], None)
            invocation.return_value(None)


class Stage:
    """a private bus with the fake services and the program on it"""

    def __init__(self, **login):
        self.daemon = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address"], stdout=subprocess.PIPE, text=True)
        self.address = self.daemon.stdout.readline().strip()
        self.logind = Logind(self.address)
        self.fprintd = Fprintd(self.address)
        self.desktop = Desktop(self.address)
        self.logind.state.update(login)
        self.log = tempfile.TemporaryFile("w+")
        environment = {**os.environ, "LANGUAGE": "C", "DBUS_SYSTEM_BUS_ADDRESS": self.address, "DBUS_SESSION_BUS_ADDRESS": self.address}
        self.program = subprocess.Popen([PROGRAM], env=environment, stdout=self.log, stderr=self.log)
        until(lambda: self.logind.asked)
        settle(0.2)

    def lock(self):
        self.logind.set(LockedHint=True)
        return self.waits()

    def locked(self):
        return self.logind.state["LockedHint"]

    def opens(self):
        return until(lambda: not self.locked())

    def waits(self, seconds=6):
        """the program is waiting for a finger"""
        return until(lambda: self.fprintd.waiting, seconds)

    def waits_again(self, claims):
        return until(lambda: self.fprintd.claims == claims and self.fprintd.waiting, 1.5)

    def frees(self):
        """the program let go of the reader"""
        return until(lambda: not self.fprintd.owner and not self.fprintd.waiting)

    def close(self):
        """returns what the program printed, or nothing if it had stopped by itself"""
        self.program.terminate()
        stopped = self.program.wait(5) != -signal.SIGTERM
        self.daemon.terminate()
        self.daemon.wait(5)
        self.log.seek(0)
        return None if stopped else self.log.read()


@case()
def an_open_session_leaves_the_reader_alone(s):
    settle(1)
    return s.fprintd.claims == 0


@case()
def a_match_unlocks_and_frees_the_reader(s):
    ok = s.lock()
    s.fprintd.result("verify-match")
    return ok and s.opens() and s.frees() and s.logind.unlocks == 1


@case(LockedHint=True)
def it_can_start_with_the_session_locked(s):
    return s.waits()


@case()
def a_password_frees_the_reader(s):
    ok = s.lock()
    s.logind.set(LockedHint=False)
    return ok and s.frees() and s.logind.unlocks == 0


@case()
def a_poor_reading_keeps_waiting(s):
    ok = s.lock()
    for name in "verify-retry-scan", "verify-remove-and-retry", "verify-finger-not-centered", "verify-match":
        s.fprintd.result(name, done=False)
    settle(0.5)
    return ok and s.locked() and s.fprintd.waiting and s.fprintd.claims == 1 and s.logind.unlocks == 0


@case()
def five_wrong_fingers_stop_it_until_the_next_unlock(s):
    ok = s.lock()
    for n in range(1, 6):
        ok = ok and s.waits_again(n)
        s.fprintd.result("verify-no-match")
    ok = ok and s.frees()
    settle(2.5)
    s.logind.sleep(True)
    s.logind.sleep(False)
    settle(2.5)
    ok = ok and s.locked() and s.logind.unlocks == 0 and s.fprintd.claims == 5 and not s.fprintd.waiting
    s.logind.set(LockedHint=False)
    settle(0.3)
    return ok and s.lock()


@case()
def the_right_finger_opens_after_a_wrong_one(s):
    ok = s.lock()
    s.fprintd.result("verify-no-match")
    ok = ok and s.waits_again(2) and s.locked()
    s.fprintd.result("verify-match")
    return ok and s.opens()


@case()
def a_wrong_finger_shows_a_message_until_the_unlock(s):
    ok = s.lock() and not s.desktop.shown
    for n in range(1, 4):
        s.fprintd.result("verify-no-match")
        ok = ok and s.waits_again(n + 1) and s.desktop.sent == n and list(s.desktop.shown.values()) == ["Failed to match fingerprint"]
    s.fprintd.result("verify-match")
    return ok and s.opens() and until(lambda: not s.desktop.shown)


@case()
def it_works_without_notifications(s):
    s.desktop.refuse = True
    ok = s.lock()
    for n in range(1, 3):
        s.fprintd.result("verify-no-match")
        ok = ok and s.waits_again(n + 1)
    s.fprintd.result("verify-match")
    return ok and s.opens() and s.frees()


@case()
def sleep_frees_the_reader_and_waking_up_takes_it_back(s):
    ok = s.lock()
    s.logind.sleep(True)
    ok = ok and s.frees()
    settle(2.5)
    ok = ok and not s.fprintd.waiting
    s.logind.sleep(False)
    return ok and s.waits(1.5)


@case()
def pressing_the_power_button_to_sleep_does_not_unlock(s):
    ok = s.lock()
    s.fprintd.result("verify-match")
    settle(0.15)
    s.logind.sleep(True)
    settle(1)
    ok = ok and s.frees()
    s.logind.sleep(False)
    settle(1)
    ok = ok and s.locked() and s.logind.unlocks == 0 and s.waits()
    s.fprintd.result("verify-match")
    return ok and s.opens()


@case()
def sleep_in_the_middle_of_an_unlock_ends_locked(s):
    ok = s.lock()
    s.logind.state["PreparingForSleep"] = True
    s.fprintd.result("verify-match")
    ok = ok and until(lambda: s.logind.unlocks == 1)
    settle(0.3)
    ok = ok and s.locked()
    s.logind.sleep(True)
    settle(0.2)
    s.logind.sleep(False)
    return ok and s.waits()


@case()
def a_password_right_after_the_finger_is_harmless(s):
    ok = s.lock()
    s.fprintd.result("verify-match")
    settle(0.1)
    s.logind.set(LockedHint=False)
    settle(0.6)
    return ok and s.logind.unlocks == 0 and s.frees() and s.lock()


@case()
def a_lock_on_the_way_to_sleep_waits_for_the_wake_up(s):
    s.logind.sleep(True)
    s.logind.set(LockedHint=True)
    settle(2.5)
    ok = s.fprintd.claims == 0
    s.logind.sleep(False)
    return ok and s.waits(1.5)


@case()
def another_user_on_the_screen_gets_the_reader(s):
    ok = s.lock()
    s.logind.set(Active=False)
    ok = ok and s.frees()
    settle(2.5)
    ok = ok and s.fprintd.claims == 1
    s.logind.set(Active=True)
    return ok and s.waits(1.5)


@case()
def a_busy_reader_is_tried_again(s):
    s.fprintd.errors["Claim"] = "AlreadyInUse"
    s.logind.set(LockedHint=True)
    ok = until(lambda: s.fprintd.claims >= 2)
    s.fprintd.errors.clear()
    return ok and s.waits()


@case()
def a_reader_that_comes_back_is_used_at_once(s):
    s.fprintd.errors["GetDefaultDevice"] = "NoSuchDevice"
    s.logind.set(LockedHint=True)
    settle(0.5)
    s.fprintd.errors.clear()
    s.fprintd.emit("/net/reactivated/Fprint", "org.freedesktop.DBus.ObjectManager", "InterfacesAdded", GLib.Variant("(oa{sa{sv}})", (READER, {})))
    ok = s.waits(0.75)
    settle(2.5)
    return ok and s.fprintd.waiting and s.fprintd.claims == 1


@case()
def without_an_enrolled_finger_it_does_not_insist(s):
    s.fprintd.errors["VerifyStart"] = "NoEnrolledPrints"
    s.logind.set(LockedHint=True)
    settle(5)
    return s.fprintd.claims == 1 and not s.fprintd.owner


@case()
def a_crash_of_fprintd_is_survived(s):
    ok = s.lock()
    s.fprintd.connection.close_sync(None)
    settle(0.5)
    s.fprintd = Fprintd(s.address)
    ok = ok and s.waits()
    s.fprintd.result("verify-match")
    return ok and s.opens() and s.frees()


@case()
def late_news_of_a_crash_of_fprintd_is_survived(s):
    s.program.send_signal(signal.SIGSTOP)
    s.logind.set(LockedHint=True)
    settle(0.2)
    s.fprintd.connection.close_sync(None)
    settle(0.2)
    s.fprintd = Fprintd(s.address)
    settle(0.2)
    s.program.send_signal(signal.SIGCONT)
    settle(3.5)
    ok = s.waits()
    s.fprintd.result("verify-match")
    return ok and s.opens() and s.frees()


@case()
def errors_of_the_reader_are_tried_again(s):
    ok = s.lock()
    for name in "verify-unknown-error", "verify-disconnected":
        claims = s.fprintd.claims
        s.fprintd.result(name)
        ok = ok and until(lambda: s.fprintd.claims == claims + 1 and s.fprintd.waiting) and s.locked()
    return ok and s.logind.unlocks == 0


@case()
def endless_errors_are_tried_slowly(s):
    s.fprintd.result_on_start = "verify-unknown-error"
    s.logind.set(LockedHint=True)
    settle(5)
    return 2 <= s.fprintd.claims <= 4


@case()
def a_match_for_another_program_does_not_count(s):
    s.fprintd.result_on_claim = "verify-match"
    ok = s.lock()
    settle(0.7)
    return ok and s.locked() and s.logind.unlocks == 0 and s.fprintd.waiting


@case()
def a_forged_match_does_not_count(s):
    ok = s.lock()
    forger = Service(s.address)
    everyone = [name for name in forger.ask_bus("ListNames")[0] if name.startswith(":")]
    for target in None, *everyone:
        forger.connection.emit_signal(target, READER, "net.reactivated.Fprint.Device", "VerifyStatus", GLib.Variant("(sb)", ("verify-match", True)))
    settle(0.7)
    return ok and s.locked() and s.logind.unlocks == 0 and s.fprintd.waiting


@case()
def an_ignored_unlock_waits_again(s):
    s.logind.ignore = True
    ok = s.lock()
    s.fprintd.result("verify-match")
    return ok and until(lambda: s.logind.unlocks == 1) and until(lambda: s.fprintd.claims == 2 and s.fprintd.waiting)


@case()
def a_refused_unlock_waits_again(s):
    s.logind.refuse = True
    ok = s.lock()
    s.fprintd.result("verify-match")
    return ok and until(lambda: s.logind.unlocks == 1) and until(lambda: s.fprintd.claims == 2 and s.fprintd.waiting)


@case()
def locking_and_unlocking_quickly_ends_right(s):
    for _ in range(15):
        s.logind.set(LockedHint=True)
        settle(0.004)
        s.logind.set(LockedHint=False)
        settle(0.004)
    ok = s.frees()
    settle(2.5)
    return ok and not s.fprintd.waiting and s.lock()


def run(name):
    test, login = CASES[name]
    stage = Stage(**login)
    try:
        ok = test(stage)
    finally:
        log = stage.close()
    ok = ok and log is not None and "Traceback" not in log and "CRITICAL" not in log
    print("ok:" if ok else "FAIL:", name.replace("_", " ") if ok else f"{name}\n{log}", flush=True)
    return ok


def main():
    if len(sys.argv) == 2:
        return run(sys.argv[1])
    # most of the time goes into waiting, so many can run at once
    with ThreadPoolExecutor(9) as pool:
        codes = list(pool.map(lambda name: subprocess.run([sys.executable, __file__, name]).returncode, CASES))
    print(f"{codes.count(0)} of {len(codes)} passed")
    return not any(codes)


sys.exit(not main())
