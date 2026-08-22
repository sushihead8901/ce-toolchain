#include <windows.h>

int WINAPI WinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance,
                   LPWSTR lpCmdLine, int nCmdShow) {
  MessageBox(NULL, L"Hello WinCE", L"Test", MB_OK);
  return 0;
}
