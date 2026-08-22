#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <windows.h>

static std::wstring report(const std::vector<int> &data) {
  std::wstring out;
  int sum = 0;
  try {
    if (data.empty()) {
      throw std::runtime_error("empty");
    }
    for (size_t i = 0; i < data.size(); ++i) {
      sum += data.at(i);
    }
    std::wostringstream os;
    os << L"sum=" << sum << L" n=" << data.size();
    out = os.str();
  } catch (const std::exception &e) {
    out = L"caught: ";
    int n = MultiByteToWideChar(CP_ACP, 0, e.what(), -1, NULL, 0);
    std::vector<wchar_t> w(n);
    MultiByteToWideChar(CP_ACP, 0, e.what(), -1, &w[0], n);
    out += &w[0];
  }
  return out;
}

int WINAPI WinMain(HINSTANCE, HINSTANCE, LPWSTR, int) {
  std::vector<int> v;
  v.push_back(2);
  v.push_back(3);
  v.push_back(5);
  std::wstring msg = L"hello c++: " + report(v);
  MessageBoxW(NULL, msg.c_str(), L"ce-toolchain", MB_OK);
  return 0;
}
