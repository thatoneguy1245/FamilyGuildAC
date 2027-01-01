// Native Win32 window (no extra libraries or runtimes).
// SPDX-License-Identifier: MIT
//go:build windows

package main

import (
	"fmt"
	"runtime"
	"strings"
	"sync"
	"syscall"
	"unsafe"
)

const hasGUI = true

var (
	user32   = syscall.NewLazyDLL("user32.dll")
	kernel32 = syscall.NewLazyDLL("kernel32.dll")
	gdi32    = syscall.NewLazyDLL("gdi32.dll")
	comctl32 = syscall.NewLazyDLL("comctl32.dll")

	pRegisterClassEx   = user32.NewProc("RegisterClassExW")
	pCreateWindowEx    = user32.NewProc("CreateWindowExW")
	pDefWindowProc     = user32.NewProc("DefWindowProcW")
	pGetMessage        = user32.NewProc("GetMessageW")
	pTranslateMessage  = user32.NewProc("TranslateMessage")
	pDispatchMessage   = user32.NewProc("DispatchMessageW")
	pPostQuitMessage   = user32.NewProc("PostQuitMessage")
	pPostMessage       = user32.NewProc("PostMessageW")
	pSendMessage       = user32.NewProc("SendMessageW")
	pSetWindowText     = user32.NewProc("SetWindowTextW")
	pShowWindow        = user32.NewProc("ShowWindow")
	pUpdateWindow      = user32.NewProc("UpdateWindow")
	pEnableWindow      = user32.NewProc("EnableWindow")
	pLoadCursor        = user32.NewProc("LoadCursorW")
	pLoadIcon          = user32.NewProc("LoadIconW")
	pMessageBox        = user32.NewProc("MessageBoxW")
	pGetSysColorBrush  = user32.NewProc("GetSysColorBrush")
	pSetTimer          = user32.NewProc("SetTimer")
	pGetModuleHandle   = kernel32.NewProc("GetModuleHandleW")
	pAttachConsole     = kernel32.NewProc("AttachConsole")
	pGetStockObject    = gdi32.NewProc("GetStockObject")
	pInitCommonCtrlsEx = comctl32.NewProc("InitCommonControlsEx")
)

const (
	wmDestroy   = 0x0002
	wmCommand   = 0x0111
	wmTimer     = 0x0113
	wmSetFont   = 0x0030
	wmAppDone   = 0x8001
	wsVisible   = 0x10000000
	wsChild     = 0x40000000
	wsFixed     = 0x00CA0000 // overlapped | caption | sysmenu | minimizebox
	idPlay      = 101
	idUpdate    = 102
	idClose     = 103
	pbmSetPos   = 0x0402
	pbmSetRange = 0x0406
)

type wndClassEx struct {
	cbSize, style                            uint32
	lpfnWndProc                              uintptr
	cbClsExtra, cbWndExtra                   int32
	hInstance, hIcon, hCursor, hbrBackground uintptr
	lpszMenuName, lpszClassName              *uint16
	hIconSm                                  uintptr
}

type point struct{ x, y int32 }
type msg struct {
	hwnd    uintptr
	message uint32
	wParam  uintptr
	lParam  uintptr
	time    uint32
	pt      point
}

type state struct {
	mu     sync.Mutex
	status string
	detail string
	frac   float64
	busy   bool
	ready  bool
	client string
}

var (
	st                      state
	cfgPath                 string
	hMain, hStatus, hDetail uintptr
	hBar, hPlay, hUpdate    uintptr
)

func u16(s string) *uint16 { p, _ := syscall.UTF16PtrFromString(s); return p }

func attachConsole() {
	pAttachConsole.Call(^uintptr(0)) // ATTACH_PARENT_PROCESS
}

func setStatus(s, d string, f float64) {
	st.mu.Lock()
	st.status, st.detail, st.frac = s, d, f
	st.mu.Unlock()
}

func startSync(forceVerify bool) {
	st.mu.Lock()
	if st.busy {
		st.mu.Unlock()
		return
	}
	st.busy, st.ready = true, false
	st.mu.Unlock()
	pEnableWindow.Call(hPlay, 0)
	pEnableWindow.Call(hUpdate, 0)
	setStatus("Checking for updates...", "", 0)
	go func() {
		cfg, notes, err := runSyncOpt(cfgPath, "", func(m string, f float64) { setStatus(m, "", f) }, forceVerify)
		st.mu.Lock()
		st.busy = false
		if err != nil {
			st.ready = false
			st.status = "Something went wrong"
			st.detail = err.Error()
		} else {
			st.ready = true
			st.client = cfg.ClientFolder
			st.status = "Ready to play!"
			if len(notes) == 0 {
				st.detail = "Everything is up to date."
			} else {
				st.detail = strings.Join(notes, "\r\n")
			}
			st.frac = 1
		}
		st.mu.Unlock()
		pPostMessage.Call(hMain, wmAppDone, 0, 0)
	}()
}

func refresh() {
	st.mu.Lock()
	s, d, f := st.status, st.detail, st.frac
	st.mu.Unlock()
	pSetWindowText.Call(hStatus, uintptr(unsafe.Pointer(u16(s))))
	pSetWindowText.Call(hDetail, uintptr(unsafe.Pointer(u16(d))))
	pSendMessage.Call(hBar, pbmSetPos, uintptr(int(f*1000)), 0)
}

func wndProc(hwnd uintptr, m uint32, w, l uintptr) uintptr {
	switch m {
	case wmTimer:
		refresh()
		return 0
	case wmAppDone:
		refresh()
		st.mu.Lock()
		ready := st.ready
		st.mu.Unlock()
		if ready {
			pEnableWindow.Call(hPlay, 1)
		}
		pEnableWindow.Call(hUpdate, 1)
		return 0
	case wmCommand:
		switch w & 0xffff {
		case idPlay:
			st.mu.Lock()
			c := st.client
			st.mu.Unlock()
			if err := launchGame(c); err != nil {
				pMessageBox.Call(hwnd, uintptr(unsafe.Pointer(u16("Could not start Wow.exe:\r\n"+err.Error()))), uintptr(unsafe.Pointer(u16("Family Guild"))), 0x10)
				return 0
			}
			pPostQuitMessage.Call(0)
		case idUpdate:
			startSync(true) // Check again = full verify
		case idClose:
			pPostQuitMessage.Call(0)
		}
		return 0
	case wmDestroy:
		pPostQuitMessage.Call(0)
		return 0
	}
	r, _, _ := pDefWindowProc.Call(hwnd, uintptr(m), w, l)
	return r
}

func mk(class, text string, style uint32, x, y, w, h int, parent uintptr, id uintptr, inst uintptr) uintptr {
	r, _, _ := pCreateWindowEx.Call(0, uintptr(unsafe.Pointer(u16(class))), uintptr(unsafe.Pointer(u16(text))),
		uintptr(style), uintptr(x), uintptr(y), uintptr(w), uintptr(h), parent, id, inst, 0)
	font, _, _ := pGetStockObject.Call(17) // DEFAULT_GUI_FONT
	pSendMessage.Call(r, wmSetFont, font, 1)
	return r
}

func runGUI(cfg string) {
	runtime.LockOSThread()
	cfgPath = cfg
	type icc struct{ size, icc uint32 }
	c := icc{8, 0x20}
	pInitCommonCtrlsEx.Call(uintptr(unsafe.Pointer(&c)))
	inst, _, _ := pGetModuleHandle.Call(0)
	cur, _, _ := pLoadCursor.Call(0, 32512)
	icon, _, _ := pLoadIcon.Call(0, 32512)
	bg, _, _ := pGetSysColorBrush.Call(15)
	cls := u16("FamilyGuildLauncher")
	wc := wndClassEx{lpfnWndProc: syscall.NewCallback(wndProc), hInstance: inst, hCursor: cur, hIcon: icon, hbrBackground: bg, lpszClassName: cls, hIconSm: icon}
	wc.cbSize = uint32(unsafe.Sizeof(wc))
	pRegisterClassEx.Call(uintptr(unsafe.Pointer(&wc)))
	hMain, _, _ = pCreateWindowEx.Call(0, uintptr(unsafe.Pointer(cls)), uintptr(unsafe.Pointer(u16("Family Guild Launcher"))),
		wsFixed|wsVisible, 0x80000000, 0x80000000, 480, 270, 0, 0, inst, 0)
	mk("STATIC", fmt.Sprintf("Welcome to Family Guild!  (launcher %s)", version), wsChild|wsVisible, 20, 15, 430, 24, hMain, 0, inst)
	hStatus = mk("STATIC", "Starting...", wsChild|wsVisible, 20, 50, 430, 22, hMain, 0, inst)
	hBar = mk("msctls_progress32", "", wsChild|wsVisible, 20, 78, 425, 22, hMain, 0, inst)
	pSendMessage.Call(hBar, pbmSetRange, 0, uintptr(1000<<16))
	hDetail = mk("STATIC", "", wsChild|wsVisible, 20, 108, 430, 70, hMain, 0, inst)
	hPlay = mk("BUTTON", "Play", wsChild|wsVisible|0x10000, 20, 185, 150, 36, hMain, idPlay, inst)
	hUpdate = mk("BUTTON", "Check again", wsChild|wsVisible, 185, 185, 130, 36, hMain, idUpdate, inst)
	mk("BUTTON", "Close", wsChild|wsVisible, 330, 185, 115, 36, hMain, idClose, inst)
	pShowWindow.Call(hMain, 5)
	pUpdateWindow.Call(hMain)
	pSetTimer.Call(hMain, 1, 150, 0)
	startSync(false)

	var m msg
	for {
		r, _, _ := pGetMessage.Call(uintptr(unsafe.Pointer(&m)), 0, 0, 0)
		if int32(r) <= 0 {
			break
		}
		pTranslateMessage.Call(uintptr(unsafe.Pointer(&m)))
		pDispatchMessage.Call(uintptr(unsafe.Pointer(&m)))
	}
}
