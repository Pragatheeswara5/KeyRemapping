import ctypes
import ctypes.wintypes as wintypes

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
VK_CAPSLOCK = 0x14
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
LLKHF_INJECTED = 0x10
VK_RETURN = 0x0D
VK_BACK = 0x08
ULONG_PTR = ctypes.c_size_t

key_mappings = {
    0x14: 0x08,  # Caps Lock -> Backspace
    0x70: 0x0D,  # F1 -> Enter
    0x91: 0x1B   # Scroll Lock -> Escape
}

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

user32.CallNextHookEx.argtypes = [
    wintypes.HHOOK,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM
]

user32.CallNextHookEx.restype = ctypes.c_ssize_t

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t)
    ]
    
class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR)
    ]
    
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR)
    ]
    
class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD)
    ]
    
class INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("ki", KEYBDINPUT),
        ("mi", MOUSEINPUT),
        ("hi", HARDWAREINPUT)
    ]

class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [
        ("type", wintypes.DWORD),
        ("u", INPUT_UNION)
    ]

user32.SendInput.argtypes = [
    wintypes.UINT,
    ctypes.POINTER(INPUT),
    ctypes.c_int
]

user32.SendInput.restype = wintypes.UINT

def send_key(vk_code, key_up=False):
    flags = KEYEVENTF_KEYUP if key_up else 0
    
    keyboard_input = INPUT(
        type=INPUT_KEYBOARD,
        ki=KEYBDINPUT(
            wVk=vk_code,
            wScan=0,
            dwFlags=flags,
            time=0,
            dwExtraInfo=0
        )
    )
    
    result = user32.SendInput(
        1,
        ctypes.byref(keyboard_input),
        ctypes.sizeof(INPUT)
    )
    
    if result != 1:
        raise ctypes.WinError(ctypes.get_last_error())

def keyboard_callback(nCode, wParam, lParam):
    if nCode >= 0:
        keyboard = ctypes.cast(
            lParam,
            ctypes.POINTER(KBDLLHOOKSTRUCT)
        ).contents
        
        if keyboard.flags & LLKHF_INJECTED:
            return user32.CallNextHookEx(
                None, nCode, wParam, lParam
            )
            
        original_key = keyboard.vkCode
        
        replacement_key = key_mappings.get(original_key)
        
        if replacement_key is not None:
            if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                send_key(replacement_key)
            elif wParam in (WM_KEYUP, WM_SYSKEYUP):
                send_key(replacement_key, key_up=True)
            
            return 1
        
        if wParam == WM_KEYDOWN:
            print("Normal key:", original_key)
            
    return user32.CallNextHookEx(
        None, nCode, wParam, lParam
    )

    
HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    ctypes.c_int,
    ctypes.c_size_t,
    ctypes.c_ssize_t
)

callback_pointer = HOOKPROC(keyboard_callback)

hook = user32.SetWindowsHookExW(
    WH_KEYBOARD_LL,
    callback_pointer,
    None,
    0
)

if not hook:
    raise ctypes.WinError(ctypes.get_last_error())

print("Keyboard hook installed!")
print("Press any key to see its virtual key code.")

msg = wintypes.MSG()

while user32.GetMessageW(
    ctypes.byref(msg), None, 0, 0
) != 0:

    user32.TranslateMessage(ctypes.byref(msg))
    user32.DispatchMessageW(ctypes.byref(msg))