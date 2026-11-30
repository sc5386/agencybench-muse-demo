#include "alias.hpp"
#include <fstream>
#include <sstream>
#include <filesystem>

namespace {
std::string escape_json(const std::string& s) {
    std::string out;
    for (char c : s) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default: out += c;
        }
    }
    return out;
}
// Parse flat JSON map {"k": "v", ...} -> pairs
std::string extract_value_after(const std::string& c, size_t key_end) {
    size_t colon = c.find(':', key_end);
    if (colon == std::string::npos) return "";
    size_t q1 = c.find('"', colon);
    if (q1 == std::string::npos) return "";
    q1++;
    std::string val;
    size_t i = q1;
    while (i < c.size()) {
        char ch = c[i];
        if (ch == '\\' && i + 1 < c.size()) {
            char n = c[i+1];
            if (n == '"') val += '"';
            else if (n == '\\') val += '\\';
            else if (n == 'n') val += '\n';
            else if (n == 'r') val += '\r';
            else if (n == 't') val += '\t';
            else val += n;
            i += 2;
        } else if (ch == '"') break;
        else { val += ch; i++; }
    }
    return val;
}
}

std::string aliases_file_path(const std::string& username) {
    return "data/aliases_" + username + ".json";
}

std::map<std::string, std::string> load_aliases(const std::string& username) {
    std::map<std::string, std::string> m;
    std::ifstream f(aliases_file_path(username));
    if (!f.good()) return m;
    std::stringstream ss;
    ss << f.rdbuf();
    std::string c = ss.str();
    // parse "key" : "value" pairs
    size_t pos = 0;
    while (pos < c.size()) {
        size_t q1 = c.find('"', pos);
        if (q1 == std::string::npos) break;
        q1++;
        std::string key;
        size_t i = q1;
        bool closed = false;
        while (i < c.size()) {
            char ch = c[i];
            if (ch == '\\' && i + 1 < c.size()) {
                char n = c[i+1];
                if (n == '"') key += '"';
                else if (n == '\\') key += '\\';
                else if (n == 'n') key += '\n';
                else key += n;
                i += 2;
            } else if (ch == '"') { closed = true; i++; break; }
            else { key += ch; i++; }
        }
        if (!closed) break;
        std::string val = extract_value_after(c, i);
        // advance pos past the value's closing quote
        size_t colon = c.find(':', i);
        size_t vq = (colon == std::string::npos) ? std::string::npos : c.find('"', colon);
        if (vq != std::string::npos) {
            size_t j = vq + 1;
            while (j < c.size()) {
                if (c[j] == '\\' && j + 1 < c.size()) { j += 2; continue; }
                if (c[j] == '"') { j++; break; }
                j++;
            }
            pos = j;
        } else {
            pos = i;
        }
        if (!key.empty()) m[key] = val;
        // avoid infinite loop
        if (pos <= q1) pos = q1 + 1;
    }
    return m;
}

bool save_aliases(const std::string& username, const std::map<std::string, std::string>& aliases) {
    std::string path = aliases_file_path(username);
    try { std::filesystem::create_directories("data"); } catch (...) {}
    std::ofstream f(path, std::ios::trunc);
    if (!f.good()) return false;
    f << "{";
    bool first = true;
    for (auto& kv : aliases) {
        if (!first) f << ",";
        first = false;
        f << "\"" << escape_json(kv.first) << "\": \"" << escape_json(kv.second) << "\"";
    }
    f << "}";
    return (bool)f;
}

bool set_alias(const std::string& username, const std::string& friend_name,
               const std::string& alias, std::string& out_message) {
    if (friend_name.empty()) { out_message = "Friend name cannot be empty"; return false; }
    if (alias.empty()) { out_message = "Alias cannot be empty"; return false; }
    auto m = load_aliases(username);
    m[friend_name] = alias;
    if (!save_aliases(username, m)) { out_message = "Failed to save alias"; return false; }
    out_message = "Alias set";
    return true;
}

std::string get_alias(const std::string& username, const std::string& friend_name) {
    auto m = load_aliases(username);
    auto it = m.find(friend_name);
    if (it == m.end()) return "";
    return it->second;
}

std::string display_name(const std::string& username, const std::string& friend_name) {
    std::string a = get_alias(username, friend_name);
    if (!a.empty()) return a;
    return friend_name;
}
