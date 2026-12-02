"""Três ações lógicas, independentes de teclado, gamepad ou toque."""
import pygame

LEFT, RIGHT, ACT = "left", "right", "act"
ACTIONS = (LEFT, RIGHT, ACT)
DEFAULT_KEYS = {LEFT: pygame.K_LEFT, RIGHT: pygame.K_RIGHT, ACT: pygame.K_SPACE}


def valid_binding(value):
    if not isinstance(value, dict) or type(value.get("index")) is not int:
        return False
    if not 0 <= value["index"] <= 255 or not isinstance(value.get("guid", "*"), str):
        return False
    kind = value.get("type")
    return kind == "button" or (kind in ("axis", "hat") and value.get("sign") in (-1, 1))


class Controls:
    def __init__(self, data=None):
        data = data if isinstance(data, dict) else {}
        raw_keys = data.get("keys", {})
        self.keys = dict(DEFAULT_KEYS)
        if (isinstance(raw_keys, dict) and set(raw_keys) == set(ACTIONS) and
                all(type(raw_keys[a]) is int and 0 <= raw_keys[a] <= 2**31 - 1 for a in ACTIONS) and
                len(set(raw_keys.values())) == 3):
            self.keys = raw_keys.copy()
        raw_pad = data.get("pad", {})
        self.pad = {}
        if (isinstance(raw_pad, dict) and set(raw_pad) == set(ACTIONS) and
                all(valid_binding(raw_pad[a]) for a in ACTIONS) and
                len({self.identity(raw_pad[a]) for a in ACTIONS}) == 3):
            self.pad = {a: raw_pad[a].copy() for a in ACTIONS}
        self.devices = {}
        self.held = {}  # physical source -> [action, next repeat]
        self.axis_state = {}
        self.capture = None
        self.last_source = "Teclado / toque"
        self.now = 0.0
        try:
            pygame.joystick.init()
            for i in range(pygame.joystick.get_count()):
                self._add_device(i)
        except pygame.error:
            pass

    @staticmethod
    def identity(binding):
        return tuple(binding.get(k) for k in ("type", "index", "sign", "guid"))

    def _add_device(self, index):
        try:
            device = pygame.joystick.Joystick(index)
            device.init()
            self.devices[device.get_instance_id()] = device
        except pygame.error:
            pass

    def guid(self, instance):
        device = self.devices.get(instance)
        return device.get_guid() if device else "*"

    def device_label(self):
        if not self.devices:
            return "Conecte um controle USB/Bluetooth ou use um adaptador de teclado."
        return ", ".join(device.get_name() for device in self.devices.values())

    def export(self):
        return {"keys": self.keys, "pad": self.pad}

    def clear(self):
        self.held.clear()
        self.axis_state.clear()

    def begin_capture(self, kind):
        self.clear()
        self.capture = {"kind": kind, "bindings": [], "message": ""}

    def cancel_capture(self):
        self.capture = None
        self.clear()

    def _candidate(self, event):
        if event.type == pygame.KEYDOWN and not getattr(event, "repeat", False):
            return event.key
        if event.type == pygame.JOYBUTTONDOWN:
            return {"type": "button", "index": event.button,
                    "guid": self.guid(event.instance_id)}
        if event.type == pygame.JOYHATMOTION and event.value[0]:
            return {"type": "hat", "index": event.hat, "sign": event.value[0],
                    "guid": self.guid(event.instance_id)}
        if event.type == pygame.JOYAXISMOTION:
            # Um eixo só pode ser capturado de novo depois de voltar ao centro.
            source = (event.instance_id, event.axis)
            sign = -1 if event.value < -0.65 else 1 if event.value > 0.65 else 0
            old = self.axis_state.get(source, 0)
            if abs(event.value) < 0.30:
                self.axis_state[source] = 0
            elif sign and sign != old:
                self.axis_state[source] = sign
                return {"type": "axis", "index": event.axis, "sign": sign,
                        "guid": self.guid(event.instance_id)}
        return None

    def capture_event(self, event):
        capture = self.capture
        is_keyboard = event.type in (pygame.KEYDOWN, pygame.KEYUP)
        if capture["kind"] == "pad" and is_keyboard:
            if event.type == pygame.KEYDOWN and event.key in (self.keys[ACT], pygame.K_SPACE):
                self.cancel_capture()
                return "cancelled"
            return None
        if capture["kind"] == "keys" and not is_keyboard:
            return None
        candidate = self._candidate(event)
        if candidate is None:
            return None
        identity = candidate if isinstance(candidate, int) else self.identity(candidate)
        existing = [b if isinstance(b, int) else self.identity(b) for b in capture["bindings"]]
        if identity in existing:
            capture["message"] = "Esse botão já foi usado. Escolha outro para esta ação."
            return None
        capture["bindings"].append(candidate)
        capture["message"] = ""
        if len(capture["bindings"]) == 3:
            mapping = dict(zip(ACTIONS, capture["bindings"]))
            if capture["kind"] == "keys":
                self.keys = mapping
            else:
                self.pad = mapping
            self.cancel_capture()
            return "saved"
        return None

    def _press(self, source, action):
        if source in self.held:
            return []
        self.held[source] = [action, self.now + 0.55]
        return [action]

    def _pad_action(self, binding):
        for action, configured in self.pad.items():
            if (configured["type"] == binding["type"] and configured["index"] == binding["index"] and
                    configured.get("sign") == binding.get("sign") and
                    configured.get("guid", "*") in ("*", binding["guid"])):
                return action
        if self.pad:
            return None
        if binding["type"] == "button" and binding["index"] == 0:
            return ACT
        if binding["type"] in ("axis", "hat") and binding["index"] == 0:
            return LEFT if binding["sign"] < 0 else RIGHT
        return None

    def event(self, event):
        if event.type == pygame.JOYDEVICEADDED:
            self._add_device(event.device_index)
            return []
        if event.type == pygame.JOYDEVICEREMOVED:
            self.devices.pop(event.instance_id, None)
            self.held = {s: v for s, v in self.held.items()
                         if not (s[0] in ("button", "axis", "hat") and s[1] == event.instance_id)}
            self.axis_state = {s: v for s, v in self.axis_state.items() if s[0] != event.instance_id}
            return []
        if event.type == pygame.WINDOWFOCUSLOST:
            self.clear()
            return []
        if self.capture:
            return []
        if event.type in (pygame.KEYDOWN, pygame.KEYUP):
            source = ("key", event.key)
            if event.type == pygame.KEYUP:
                self.held.pop(source, None)
                return []
            if getattr(event, "repeat", False):
                return []
            # Configuração tem prioridade; padrões continuam como atalhos quando livres.
            effective = {key: action for action, key in self.keys.items()}
            for action, key in DEFAULT_KEYS.items():
                effective.setdefault(key, action)
            action = effective.get(event.key)
            if action:
                self.last_source = "Teclado"
                return self._press(source, action)
        if event.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
            source = ("button", event.instance_id, event.button)
            if event.type == pygame.JOYBUTTONUP:
                self.held.pop(source, None)
                return []
            binding = {"type": "button", "index": event.button, "guid": self.guid(event.instance_id)}
            action = self._pad_action(binding)
            if action:
                self.last_source = "Controle externo"
                return self._press(source, action)
        if event.type in (pygame.JOYAXISMOTION, pygame.JOYHATMOTION):
            kind = "axis" if event.type == pygame.JOYAXISMOTION else "hat"
            index = event.axis if kind == "axis" else event.hat
            source = (kind, event.instance_id, index)
            value = event.value if kind == "axis" else event.value[0]
            old = self.held.get(source)
            if abs(value) < 0.30:
                self.held.pop(source, None)
            elif abs(value) > 0.65:
                sign = -1 if value < 0 else 1
                binding = {"type": kind, "index": index, "sign": sign,
                           "guid": self.guid(event.instance_id)}
                action = self._pad_action(binding)
                if old and old[0] != action:
                    self.held.pop(source, None)
                if action and (old is None or old[0] != action):
                    self.held.pop(source, None)
                    self.last_source = "Controle externo"
                    return self._press(source, action)
        return []

    def repeat(self, now):
        self.now = now
        repeated = []
        for action_data in self.held.values():
            action, due = action_data
            if action != ACT and now >= due:
                if action not in repeated:
                    repeated.append(action)
                action_data[1] = now + 0.25
        return repeated

    def key_label(self, action):
        key = self.keys[action]
        return {pygame.K_LEFT: "←", pygame.K_RIGHT: "→", pygame.K_SPACE: "ESPAÇO"}.get(
            key, pygame.key.name(key).upper())
