#include "search.hpp"
#include <cctype>
#include <filesystem>
#include <fstream>
#include <sstream>

std::string to_lower_copy(const std::string& s) {
    std::string o = s;
    for (auto& c : o) c = (char)std::tolower((unsigned char)c);
    return o;
}

std::string highlight_match(const std::string& text, const std::string& keyword) {
    if (keyword.empty()) return text;
    std::string low_text = to_lower_copy(text);
    std::string low_kw = to_lower_copy(keyword);
    std::string out;
    size_t pos = 0;
    size_t klen = keyword.size();
    while (true) {
        size_t f = low_text.find(low_kw, pos);
        if (f == std::string::npos) {
            out += text.substr(pos);
            break;
        }
        out += text.substr(pos, f - pos);
        out += "[[";
        out += text.substr(f, klen);
        out += "]]";
        pos = f + klen;
    }
    return out;
}

static void split_history_line(const std::string& line, std::string& date,
                               std::string& sender, std::string& text) {
    // Format: ISO8601 | sender | text
    size_t p1 = line.find(" | ");
    if (p1 == std::string::npos) { date = ""; sender = ""; text = line; return; }
    date = line.substr(0, p1);
    size_t p2 = line.find(" | ", p1 + 3);
    if (p2 == std::string::npos) { sender = line.substr(p1 + 3); text = ""; return; }
    sender = line.substr(p1 + 3, p2 - (p1 + 3));
    text = line.substr(p2 + 3);
}

std::vector<SearchResult> search_logs(const std::string& username, const std::string& keyword) {
    std::vector<SearchResult> out;
    if (keyword.empty()) return out;
    std::string dir = "data/history/" + username;
    namespace fs = std::filesystem;
    std::error_code ec;
    if (!fs::exists(dir, ec)) return out;
    std::string low_kw = to_lower_copy(keyword);
    for (auto& entry : fs::directory_iterator(dir, ec)) {
        if (ec) break;
        if (!entry.is_regular_file(ec)) continue;
        std::string path = entry.path().string();
        if (path.size() < 4 || path.substr(path.size() - 4) != ".log") continue;
        std::string fname = entry.path().stem().string(); // friend name
        std::ifstream f(path);
        if (!f.good()) continue;
        std::string line;
        while (std::getline(f, line)) {
            if (!line.empty() && line.back() == '\r') line.pop_back();
            if (line.empty()) continue;
            std::string low_line = to_lower_copy(line);
            if (low_line.find(low_kw) == std::string::npos) continue;
            std::string date, sender, text;
            split_history_line(line, date, sender, text);
            // Highlight within the message text; if keyword only in date/sender, highlight whole line
            std::string snippet = highlight_match(text, keyword);
            if (snippet == text && low_line.find(low_kw) != std::string::npos) {
                // keyword matched outside text (e.g. sender/date); highlight full line
                snippet = highlight_match(line, keyword);
            }
            SearchResult r;
            r.friend_name = fname;
            r.date = date;
            r.sender = sender;
            r.snippet = snippet;
            r.raw_line = line;
            out.push_back(r);
        }
    }
    return out;
}

std::string format_search_result(const SearchResult& r) {
    // Output format: [<friend>] <date> | ...[[match]]...
    std::string s = "[" + r.friend_name + "] " + r.date + " | " + r.snippet;
    return s;
}
