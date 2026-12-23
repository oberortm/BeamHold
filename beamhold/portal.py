"""Connection to the XDG desktop portal, shared by screen capture and shortcuts."""
import asyncio
import uuid

APP_ID = "io.beamhold.BeamHold"  # Name of the .desktop file.
SERVICE = "org.freedesktop.portal.Desktop"
PATH = "/org/freedesktop/portal/desktop"
REQUEST = "org.freedesktop.portal.Request"
SESSION = "org.freedesktop.portal.Session"


class Portal:
    def __init__(self, interface, cancel):
        self.interface = interface
        self.cancel = cancel  # threading.Event set by the UI thread
        self.pending = {}
        self.session = None
        self.closed = False
        self.on_signal = lambda message: None

    async def connect(self):
        from dbus_next import Message, MessageType
        from dbus_next.aio import MessageBus
        self.bus = await MessageBus(negotiate_unix_fd=True).connect()
        self.sender = self.bus.unique_name.lstrip(":").replace(".", "_")
        self.bus.add_message_handler(self.handle)
        for interface in (self.interface, REQUEST, SESSION):
            reply = await self.bus.call(Message(
                destination="org.freedesktop.DBus", path="/org/freedesktop/DBus", interface="org.freedesktop.DBus",
                member="AddMatch", signature="s", body=[f"type='signal',sender='{SERVICE}',interface='{interface}'"]))
            if reply.message_type == MessageType.ERROR:
                raise RuntimeError("Desktop-Schnittstelle nicht erreichbar")
        # Current portals reject shortcuts from apps without an ID. Registration must
        # be the first portal call and needs the installed .desktop file. Older
        # portals lack this interface, so a failure alone is not fatal.
        try:
            await self.call("Register", "sa{sv}", [APP_ID, {}], interface="org.freedesktop.host.portal.Registry")
        except RuntimeError:
            pass

    def handle(self, message):
        from dbus_next import MessageType
        if message.message_type != MessageType.SIGNAL:
            return
        if message.interface == REQUEST and message.member == "Response":
            future = self.pending.get(message.path)
            if future and not future.done():
                future.set_result(message.body)
        elif message.interface == SESSION and message.member == "Closed" and message.path == self.session:
            self.closed = True
        else:
            self.on_signal(message)

    async def message(self, member, signature="", body=None, path=PATH, interface=None):
        from dbus_next import Message, MessageType
        reply = await asyncio.wait_for(self.bus.call(Message(
            destination=SERVICE, path=path, interface=interface or self.interface,
            member=member, signature=signature, body=body or [])), 15)
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(reply.body[0] if reply.body else reply.error_name)
        return reply

    async def call(self, *args, **kwargs):
        return (await self.message(*args, **kwargs)).body

    async def request(self, member, signature, body, options, timeout, aborted):
        """Call a method that answers through a Request object, often after a dialog."""
        from dbus_next import Variant
        token = "beamhold_" + uuid.uuid4().hex
        path = f"{PATH}/request/{self.sender}/{token}"
        future = asyncio.get_running_loop().create_future()
        self.pending[path] = future  # before the call: portals can reply immediately
        actual = path
        try:
            actual = (await self.call(member, signature, body + [{**options, "handle_token": Variant("s", token)}]))[0]
            self.pending[actual] = future
            for _ in range(int(timeout * 10)):
                if future.done():
                    code, result = future.result()
                    if code:
                        raise RuntimeError(aborted)
                    return result
                if self.cancel.is_set():
                    break
                await asyncio.sleep(0.1)
            try:
                await self.call("Close", path=actual, interface=REQUEST)
            except Exception:
                pass
            raise RuntimeError(aborted)
        finally:
            self.pending.pop(path, None)
            self.pending.pop(actual, None)

    async def create_session(self, token, aborted):
        from dbus_next import Variant
        result = await self.request("CreateSession", "a{sv}", [], {"session_handle_token": Variant("s", token)}, 15, aborted)
        self.session = result["session_handle"].value

    async def wait(self):
        """Keep the session open until the user or the desktop ends it."""
        while not self.cancel.is_set() and not self.closed:
            await asyncio.sleep(0.05)

    async def close(self):
        if self.session and not self.closed:
            try:
                await self.call("Close", path=self.session, interface=SESSION)
            except Exception:
                pass
        if hasattr(self, "bus"):
            self.bus.disconnect()
