#include "friends.hpp"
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
std::string extract_field(const std::string& obj, const std::string& key) {
    std::string pat = "\"" + key + "\"";
    size_t pos = obj.find(pat);
    if (pos == std::string::npos) return "";
    pos += pat.size();
    while (pos < obj.size() && (obj[pos]==' '||obj[pos]=='\t'||obj[pos]=='\n'||obj[pos]=='\r')) pos++;
    if (pos >= obj.size() || obj[pos] != ':') return "";
    pos++;
    while (pos < obj.size() && (obj[pos]==' '||obj[pos]=='\t'||obj[pos]=='\n'||obj[pos]=='\r')) pos++;
    if (pos >= obj.size() || obj[pos] != '"') return "";
    pos++;
    std::string val;
    while (pos < obj.size()) {
        char c = obj[pos];
        if (c == '\\' && pos + 1 < obj.size()) {
            char n = obj[pos+1];
            if (n == '"') val += '"';
            else if (n == '\\') val += '\\';
            else if (n == 'n') val += '\n';
            else if (n == 'r') val += '\r';
            else if (n == 't') val += '\t';
            else val += n;
            pos += 2;
        } else if (c == '"') break;
        else { val += c; pos++; }
    }
    return val;
}
bool has_field(const std::string& obj, const std::string& key) {
    return obj.find("\"" + key + "\"") != std::string::npos;
}
}

std::string friends_file_path(const std::string& username) {
    return "data/friends_" + username + ".json";
}

std::vector<FriendEntry> load_friends(const std::string& username) {
    std::vector<FriendEntry> v;
    std::string path = friends_file_path(username);
    std::ifstream f(path);
    if (!f.good()) return v;
    std::stringstream ss;
    ss << f.rdbuf();
    std::string content = ss.str();
    size_t pos = 0;
    while (true) {
        size_t s = content.find('{', pos);
        if (s == std::string::npos) break;
        size_t e = content.find('}', s);
        if (e == std::string::npos) break;
        std::string obj = content.substr(s, e - s + 1);
        if (has_field(obj, "user")) {
            FriendEntry fe;
            fe.user = extract_field(obj, "user");
            fe.status = extract_field(obj, "status");
            if (fe.status != "online" && fe.status != "offline") fe.status = "offline";
            if (!fe.user.empty()) v.push_back(fe);
        }
        pos = e + 1;
    }
    return v;
}

bool save_friends(const std::string& username, const std::vector<FriendEntry>& friends) {
    std::string path = friends_file_path(username);
    try { std::filesystem::create_directories("data"); } catch (...) {}
    std::ofstream f(path, std::ios::trunc);
    if (!f.good()) return false;
    f << "[";
    for (size_t i = 0; i < friends.size(); ++i) {
        if (i > 0) f << ",";
        f << "{\"user\": \"" << escape_json(friends[i].user) << "\", \"status\": \"" << escape_json(friends[i].status) << "\"}";
        // Use format with space; rewrite compact below to canonical {"user": "...", "status": "..."}
    }
    f << "]";
    return (bool)f;
}

bool add_friend(const std::string& username, const std::string& friend_name, std::string& out_message) {
    if (friend_name.empty()) { out_message = "Friend name cannot be empty"; return false; }
    auto v = load_friends(username);
    for (auto& e : v) if (e.user == friend_name) { out_message = "Already a friend"; return false; }
    v.push_back(FriendEntry{friend_name, "offline"});
    if (!save_friends(username, v)) { out_message = "Failed to save friends"; return false; }
    out_message = "Friend added";
    return true;
}

bool remove_friend(const std::string& username, const std::string& friend_name, std::string& out_message) {
    auto v = load_friends(username);
    bool found = false;
    std::vector<FriendEntry> nv;
    for (auto& e : v) {
        if (e.user == friend_name) found = true;
        else nv.push_back(e);
    }
    if (!found) { out_message = "Friend not found"; return false; }
    if (!save_friends(username, nv)) { out_message = "Failed to save friends"; return false; }
    out_message = "Friend removed";
    return true;
}
