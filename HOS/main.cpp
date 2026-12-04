// HOS dashboard prototype. Build workflow trigger after SDK directory fix.
#include <windows.h>

#define SCREEN_W 480
#define SCREEN_H 272

static bool g_noGpsPage = false;
static RECT g_pageButton = { 386, 214, 466, 260 };
static RECT g_menuButton = { 386, 158, 466, 204 };

static void Text(HDC dc, int x, int y, const wchar_t* value, COLORREF color, int size) {
    SetTextColor(dc, color);
    LOGFONT lf;
    ZeroMemory(&lf, sizeof(lf));
    lf.lfHeight = size;
    lf.lfWeight = FW_NORMAL;
    lf.lfCharSet = DEFAULT_CHARSET;
    lf.lfOutPrecision = OUT_DEFAULT_PRECIS;
    lf.lfClipPrecision = CLIP_DEFAULT_PRECIS;
    lf.lfQuality = DEFAULT_QUALITY;
    lf.lfPitchAndFamily = DEFAULT_PITCH | FF_SWISS;
    lstrcpy(lf.lfFaceName, L"ArialL");
    HFONT font = CreateFontIndirect(&lf);
    HFONT old = (HFONT)SelectObject(dc, font);
    TextOutW(dc, x, y, value, lstrlenW(value));
    SelectObject(dc, old);
    if (font) DeleteObject(font);
}

static void Panel(HDC dc, int x, int y, int w, int h, COLORREF fill) {
    HBRUSH brush = CreateSolidBrush(fill);
    HPEN pen = CreatePen(PS_SOLID, 1, RGB(55, 68, 78));
    HBRUSH oldBrush = (HBRUSH)SelectObject(dc, brush);
    HPEN oldPen = (HPEN)SelectObject(dc, pen);
    RoundRect(dc, x, y, x + w, y + h, 8, 8);
    SelectObject(dc, oldBrush);
    SelectObject(dc, oldPen);
    DeleteObject(brush);
    DeleteObject(pen);
}

static void Button(HDC dc, const RECT* r, const wchar_t* label) {
    Panel(dc, r->left, r->top, r->right-r->left, r->bottom-r->top, RGB(32, 48, 59));
    Text(dc, r->left + 13, r->top + 13, label, RGB(225, 237, 242), 18);
}

static void Header(HDC dc) {
    Text(dc, 14, 8, L"HAMANDAIOSE OSL", RGB(230, 239, 243), 19);
    Text(dc, 16, 31, L"BIKE EDITION  |  MAESTRO 5310L", RGB(110, 176, 190), 11);
    Text(dc, 280, 16, L"GPS  READY*L", RGB(117, 196, 153), 13);
    Text(dc, 280, 34, L"BATTERY  --L", RGB(180, 190, 196), 11);
}

static void DrawRpmDemo(HDC dc, int x, int y) {
    Text(dc, x, y, L"RPML", RGB(160, 183, 193), 12);
    Text(dc, x + 39, y, L"DEMOL", RGB(224, 170, 85), 10);
    for (int i = 0; i < 8; ++i) {
        COLORREF c = (i < 3) ? RGB(79, 174, 137) : RGB(49, 67, 77);
        HBRUSH b = CreateSolidBrush(c);
        RECT r = { x + i * 13, y + 20, x + i * 13 + 9, y + 34 };
        FillRect(dc, &r, b);
        DeleteObject(b);
    }
}

static void DrawMap(HDC dc) {
    Panel(dc, 174, 75, 202, 174, RGB(18, 31, 39));
    HPEN grid = CreatePen(PS_SOLID, 1, RGB(38, 61, 69));
    HPEN old = (HPEN)SelectObject(dc, grid);
    for (int x = 188; x < 370; x += 28) {
        MoveToEx(dc, x, 84, NULL); LineTo(dc, x, 239);
    }
    for (int y = 91; y < 245; y += 25) {
        MoveToEx(dc, 180, y, NULL); LineTo(dc, 370, y);
    }
    SelectObject(dc, old); DeleteObject(grid);
    HPEN route = CreatePen(PS_SOLID, 3, RGB(63, 163, 218));
    old = (HPEN)SelectObject(dc, route);
    MoveToEx(dc, 198, 211, NULL); LineTo(dc, 240, 180);
    LineTo(dc, 282, 188); LineTo(dc, 344, 117);
    SelectObject(dc, old); DeleteObject(route);
    HBRUSH dot = CreateSolidBrush(RGB(80, 184, 245));
    HBRUSH oldBrush = (HBRUSH)SelectObject(dc, dot);
    Ellipse(dc, 234, 174, 247, 187);
    SelectObject(dc, oldBrush); DeleteObject(dot);
    Text(dc, 187, 220, L"POSITION PREVIEWL", RGB(125, 157, 169), 10);
}

static void DrawMainPage(HDC dc) {
    Panel(dc, 12, 65, 148, 184, RGB(24, 37, 46));
    Text(dc, 24, 76, L"NEXT SERVICEL", RGB(137, 166, 177), 11);
    Text(dc, 24, 94, L"NOT SETL", RGB(230, 238, 240), 15);
    Text(dc, 24, 128, L"SPEEDL", RGB(137, 166, 177), 12);
    Text(dc, 21, 143, L"--L", RGB(245, 248, 249), 49);
    Text(dc, 111, 173, L"MPHL", RGB(137, 166, 177), 12);
    Text(dc, 24, 211, L"TRIP  --.- miL", RGB(205, 218, 223), 14);
    Panel(dc, 174, 65, 202, 1, RGB(24, 37, 46));
    DrawMap(dc);
    Panel(dc, 386, 65, 80, 80, RGB(24, 37, 46));
    DrawRpmDemo(dc, 395, 83);
    Button(dc, &g_menuButton, L"MENUL");
    Button(dc, &g_pageButton, L"PAGEL");
    Text(dc, 389, 264, L"1 / 2L", RGB(130, 153, 163), 10);
}

static void DrawNoGpsPage(HDC dc) {
    Panel(dc, 12, 65, 354, 184, RGB(24, 37, 46));
    Text(dc, 26, 78, L"SPEEDL", RGB(137, 166, 177), 12);
    Text(dc, 23, 97, L"--L", RGB(245, 248, 249), 58);
    Text(dc, 140, 129, L"MPHL", RGB(137, 166, 177), 14);
    Text(dc, 26, 177, L"TRIP  --.- miL", RGB(205, 218, 223), 16);
    Text(dc, 26, 215, L"GPS PAGE HIDDENL", RGB(130, 153, 163), 11);
    Panel(dc, 386, 65, 80, 80, RGB(24, 37, 46));
    DrawRpmDemo(dc, 395, 83);
    Button(dc, &g_menuButton, L"MENUL");
    Button(dc, &g_pageButton, L"PAGEL");
    Text(dc, 389, 264, L"2 / 2L", RGB(130, 153, 163), 10);
}

static void Paint(HWND hwnd) {
    PAINTSTRUCT ps;
    HDC dc = BeginPaint(hwnd, &ps);
    RECT area;
    GetClientRect(hwnd, &area);
    HBRUSH bg = CreateSolidBrush(RGB(11, 19, 25));
    FillRect(dc, &area, bg);
    DeleteObject(bg);
    Header(dc);
    if (g_noGpsPage) DrawNoGpsPage(dc);
    else DrawMainPage(dc);
    EndPaint(hwnd, &ps);
}

static LRESULT CALLBACK WindowProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_PAINT:
        Paint(hwnd);
        return 0;
    case WM_LBUTTONDOWN: {
        int x = LOWORD(lp), y = HIWORD(lp);
        if (x >= g_pageButton.left && x <= g_pageButton.right &&
            y >= g_pageButton.top && y <= g_pageButton.bottom) {
            g_noGpsPage = !g_noGpsPage;
            InvalidateRect(hwnd, NULL, TRUE);
            return 0;
        }
        if (x >= g_menuButton.left && x <= g_menuButton.right &&
            y >= g_menuButton.top && y <= g_menuButton.bottom) {
            MessageBoxW(hwnd,
                L"HAMANDAIOSE OS\n\nSettings and live sensor support are planned.L",
                L"HOS MENUL", MB_OK | MB_ICONINFORMATION);
            return 0;
        }
        return 0;
    }
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE, LPSTR, int show) {
    WNDCLASSW wc;
    ZeroMemory(&wc, sizeof(wc));
    wc.lpfnWndProc = WindowProc;
    wc.hInstance = instance;
    wc.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH);
    wc.lpszClassName = L"HamandaioseOSWindowL";
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    if (!RegisterClassW(&wc)) return 1;
    HWND hwnd = CreateWindowExW(0, wc.lpszClassName, L"Hamandaiose OSL",
        WS_POPUP | WS_VISIBLE, 0, 0, SCREEN_W, SCREEN_H,
        NULL, NULL, instance, NULL);
    if (!hwnd) return 2;
    ShowWindow(hwnd, show);
    UpdateWindow(hwnd);
    MSG msg;
    while (GetMessage(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessage(&msg);
    }
    return (int)msg.wParam;
}
