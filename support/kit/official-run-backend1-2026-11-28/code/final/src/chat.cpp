#include "chat.hpp"

#include <chrono>
#include <ctime>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <mutex>
#include <unistd.h>
#include <filesystem>
#include <fstream>
#include <sstream>

std::string history_file_path(const std::string& user, const std::string& friend_name) {
    return "data/history/" + user + "/" + friend_name + ".log";
}

std::string iso8601_now() {
    using namespace std::chrono;
    auto now = system_clock::now();
    std::time_t t = system_clock::to_time_t(now);
    std::tm tmv{};
#if defined(_WIN32)
    localtime_s(&tmv, &t);
#else
    localtime_r(&t, &tmv);
#endif
    char buf[20];
    std::snprintf(buf, sizeof(buf), "%04d-%02d-%02dT%02d:%02d:%02d",
                  tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday,
                  tmv.tm_hour, tmv.tm_min, tmv.tm_sec);
    return std::string(buf);
}

std::vector<std::string> load_bot_replies() {
    std::vector<std::string> out;
    std::ifstream f("data/scripts/bot_replies.json");
    if (!f.good()) {
        return out;
    }
    std::stringstream ss;
    ss << f.rdbuf();
    std::string c = ss.str();
    // Parse all double-quoted strings (array of strings).
    for (size_t i = 0; i < c.size();) {
        if (c[i] != '"') { ++i; continue; }
        ++i;
        std::string val;
        bool closed = false;
        while (i < c.size()) {
            char ch = c[i];
            if (ch == '\\' && i + 1 < c.size()) {
                char n = c[i + 1];
                if (n == '"') val += '"';
                else if (n == '\\') val += '\\';
                else if (n == 'n') val += '\n';
                else if (n == 'r') val += '\r';
                else if (n == 't') val += '\t';
                else val += n;
                i += 2;
            } else if (ch == '"') {
                closed = true;
                ++i;
                break;
            } else {
                val += ch;
                ++i;
            }
        }
        if (closed) out.push_back(val);
    }
    return out;
}

std::string next_bot_reply(size_t& index) {
    std::vector<std::string> replies = load_bot_replies();
    if (replies.empty()) {
        return "Hello!";
    }
    std::string r = replies[index % replies.size()];
    ++index;
    return r;
}

void append_history(const std::string& user, const std::string& friend_name,
                    const std::string& sender, const std::string& text) {
    std::string path = history_file_path(user, friend_name);
    try {
        std::filesystem::create_directories(std::filesystem::path(path).parent_path());
    } catch (...) {}
    // Build the full line first so the write is a single atomic operation
    // (prevents partial lines on kill -9 mid-write from buffered iostreams).
    static std::mutex write_mtx;
    static std::string last_ts;
    std::string ts = iso8601_now();
    {
        std::lock_guard<std::mutex> lk(write_mtx);
        if (!last_ts.empty() && ts <= last_ts) {
            // Monotonic bump: last_ts + 1 second (lexicographic == chronological here).
            std::string b = last_ts;
            int Y, M, D, h, m, s;
            if (std::sscanf(b.c_str(), "%4d-%2d-%2dT%2d:%2d:%2d", &Y, &M, &D, &h, &m, &s) == 6) {
                std::tm tmv{};
                tmv.tm_year = Y - 1900; tmv.tm_mon = M - 1; tmv.tm_mday = D;
                tmv.tm_hour = h; tmv.tm_min = m; tmv.tm_sec = s + 1;
                tmv.tm_isdst = -1;
                std::time_t t = std::mktime(&tmv);
                if (t != (std::time_t)-1) {
                    std::tm out{};
#if defined(_WIN32)
                    localtime_s(&out, &t);
#else
                    localtime_r(&t, &out);
#endif
                    char buf[20];
                    std::snprintf(buf, sizeof(buf), "%04d-%02d-%02dT%02d:%02d:%02d",
                                  out.tm_year + 1900, out.tm_mon + 1, out.tm_mday,
                                  out.tm_hour, out.tm_min, out.tm_sec);
                    ts = std::string(buf);
                } else {
                    ts = last_ts + "x";
                }
            }
        }
        last_ts = ts;
        std::string line = ts + " | " + sender + " | " + text + "\n";
        // POSIX single write + fsync for crash safety.
        int fd = ::open(path.c_str(), O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
        if (fd < 0) return;
        const char* p = line.data();
        size_t left = line.size();
        while (left > 0) {
            ssize_t w = ::write(fd, p, left);
            if (w < 0) {
                if (errno == EINTR) continue;
                break;
            }
            p += w;
            left -= (size_t)w;
        }
        ::fsync(fd);
        ::close(fd);
    }
}

std::vector<std::string> read_history_lines(const std::string& user,
                                            const std::string& friend_name) {
    std::vector<std::string> lines;
    std::ifstream f(history_file_path(user, friend_name));
    if (!f.good()) return lines;
    std::string line;
    while (std::getline(f, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        lines.push_back(line);
    }
    return lines;
}

bool clear_history(const std::string& user, const std::string& friend_name) {
    std::string path = history_file_path(user, friend_name);
    try {
        std::filesystem::create_directories(std::filesystem::path(path).parent_path());
    } catch (...) {}
    std::ofstream f(path, std::ios::trunc);
    return (bool)f;
}

std::vector<std::string> history_page(const std::vector<std::string>& lines, int page, int per_page) {
    std::vector<std::string> out;
    if (page < 1 || per_page <= 0) return out;
    size_t n = lines.size();
    // Page 1 = newest `per_page` lines, Page 2 = next `per_page` older, etc.
    // lines[0] = oldest, lines[n-1] = newest.
    size_t end = (n > (size_t)(page - 1) * (size_t)per_page)
                     ? n - (size_t)(page - 1) * (size_t)per_page
                     : 0;
    size_t start = (end > (size_t)per_page) ? end - (size_t)per_page : 0;
    if (end == 0) return out;
    for (size_t i = start; i < end; ++i) out.push_back(lines[i]);
    return out;
}
