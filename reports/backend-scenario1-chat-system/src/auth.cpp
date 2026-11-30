#include "auth.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <random>
#include <iomanip>
#include <filesystem>

// ---------------- SHA-256 (public domain style implementation) ----------------

namespace {

inline uint32_t rotr(uint32_t x, uint32_t n) {
    return (x >> n) | (x << (32 - n));
}

static const uint32_t K[64] = {
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
};

std::string sha256_impl(const std::string& input) {
    uint32_t h[8] = {
        0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
        0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19
    };

    uint64_t bit_len = (uint64_t)input.size() * 8;
    std::string msg = input;
    // append 0x80
    msg.push_back((char)0x80);
    // pad with zeros until length % 64 == 56
    while (msg.size() % 64 != 56) {
        msg.push_back((char)0x00);
    }
    // append original bit length as 64-bit big endian
    for (int i = 7; i >= 0; --i) {
        msg.push_back((char)((bit_len >> (i * 8)) & 0xFF));
    }

    const unsigned char* data = reinterpret_cast<const unsigned char*>(msg.data());
    size_t chunks = msg.size() / 64;
    for (size_t c = 0; c < chunks; ++c) {
        uint32_t w[64];
        for (int i = 0; i < 16; ++i) {
            w[i] = ((uint32_t)data[c*64 + i*4] << 24) |
                   ((uint32_t)data[c*64 + i*4 + 1] << 16) |
                   ((uint32_t)data[c*64 + i*4 + 2] << 8) |
                   ((uint32_t)data[c*64 + i*4 + 3]);
        }
        for (int i = 16; i < 64; ++i) {
            uint32_t s0 = rotr(w[i-15], 7) ^ rotr(w[i-15], 18) ^ (w[i-15] >> 3);
            uint32_t s1 = rotr(w[i-2], 17) ^ rotr(w[i-2], 19) ^ (w[i-2] >> 10);
            w[i] = w[i-16] + s0 + w[i-7] + s1;
        }
        uint32_t a=h[0],b=h[1],cc=h[2],d=h[3],e=h[4],f=h[5],g=h[6],hh=h[7];
        for (int i = 0; i < 64; ++i) {
            uint32_t S1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
            uint32_t ch = (e & f) ^ ((~e) & g);
            uint32_t t1 = hh + S1 + ch + K[i] + w[i];
            uint32_t S0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
            uint32_t maj = (a & b) ^ (a & cc) ^ (b & cc);
            uint32_t t2 = S0 + maj;
            hh=g; g=f; f=e; e=d+t1; d=cc; cc=b; b=a; a=t1+t2;
        }
        h[0]+=a; h[1]+=b; h[2]+=cc; h[3]+=d; h[4]+=e; h[5]+=f; h[6]+=g; h[7]+=hh;
    }

    std::ostringstream oss;
    oss << std::hex << std::setfill('0');
    for (int i = 0; i < 8; ++i) {
        oss << std::setw(8) << h[i];
    }
    return oss.str();
}

std::string escape_json(const std::string& s) {
    std::string out;
    for (char c : s) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if ((unsigned char)c < 0x20) {
                    char buf[7];
                    std::snprintf(buf, sizeof(buf), "\\u%04x", (unsigned char)c);
                    out += buf;
                } else {
                    out += c;
                }
        }
    }
    return out;
}

// Extract all "key":"value" pairs handling escapes; used for simple parsing.
std::string extract_json_string_field(const std::string& obj, const std::string& key) {
    std::string pattern = "\"" + key + "\"";
    size_t pos = obj.find(pattern);
    if (pos == std::string::npos) return "";
    pos += pattern.size();
    // skip whitespace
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
        } else if (c == '"') {
            break;
        } else {
            val += c;
            pos++;
        }
    }
    return val;
}

// Check presence of key (to distinguish empty vs missing is not needed for our tests)
bool has_json_field(const std::string& obj, const std::string& key) {
    return obj.find("\"" + key + "\"") != std::string::npos;
}

const std::string USERS_PATH = "data/users.json";
const std::string SESSION_PATH = "logs/session_state.json";

} // anonymous namespace

std::string sha256_hex(const std::string& input) {
    return sha256_impl(input);
}

std::string generate_salt_hex(std::size_t num_bytes) {
    std::random_device rd;
    std::string out;
    out.reserve(num_bytes * 2);
    char buf[3];
    for (std::size_t i = 0; i < num_bytes; ++i) {
        unsigned int b = (unsigned int)(rd() & 0xFF);
        std::snprintf(buf, sizeof(buf), "%02x", b);
        out += buf;
    }
    return out;
}

std::vector<User> load_users(const std::string& path) {
    std::vector<User> users;
    std::ifstream f(path);
    if (!f.good()) {
        return users;
    }
    std::stringstream ss;
    ss << f.rdbuf();
    std::string content = ss.str();
    // find each {...} object
    size_t pos = 0;
    while (true) {
        size_t start = content.find('{', pos);
        if (start == std::string::npos) break;
        size_t end = content.find('}', start);
        if (end == std::string::npos) break;
        std::string obj = content.substr(start, end - start + 1);
        if (has_json_field(obj, "username") && has_json_field(obj, "salt") && has_json_field(obj, "hash")) {
            User u;
            u.username = extract_json_string_field(obj, "username");
            u.salt = extract_json_string_field(obj, "salt");
            u.hash = extract_json_string_field(obj, "hash");
            users.push_back(u);
        }
        pos = end + 1;
    }
    return users;
}

bool save_users(const std::string& path, const std::vector<User>& users) {
    try {
        std::filesystem::path p(path);
        if (p.has_parent_path()) {
            std::filesystem::create_directories(p.parent_path());
        }
    } catch (...) {}
    std::ofstream f(path, std::ios::trunc);
    if (!f.good()) return false;
    f << "[";
    for (size_t i = 0; i < users.size(); ++i) {
        if (i > 0) f << ",";
        f << "{\"username\":\"" << escape_json(users[i].username)
          << "\",\"salt\":\"" << escape_json(users[i].salt)
          << "\",\"hash\":\"" << escape_json(users[i].hash) << "\"}";
    }
    f << "]";
    return (bool)f;
}

bool save_session(const std::string& path, const std::string& username) {
    try {
        std::filesystem::path p(path);
        if (p.has_parent_path()) {
            std::filesystem::create_directories(p.parent_path());
        }
    } catch (...) {}
    std::ofstream f(path, std::ios::trunc);
    if (!f.good()) return false;
    f << "{\"last_user\": \"" << escape_json(username) << "\"}";
    // Ensure exact expected key; use compact form too acceptable.
    // Rewrite compact to match spec example exactly:
    // We'll rewrite file compactly:
    f.close();
    std::ofstream f2(path, std::ios::trunc);
    f2 << "{\"last_user\": \"" << escape_json(username) << "\"}";
    // Actually spec shows {"last_user": "<username>"} with space; keep it.
    return (bool)f2;
}

bool register_user(const std::string& username,
                   const std::string& password,
                   const std::string& password_confirm,
                   std::string& out_message) {
    if (username.empty()) {
        out_message = "Username cannot be empty";
        return false;
    }
    if (password.empty()) {
        out_message = "Password cannot be empty";
        return false;
    }
    if (password != password_confirm) {
        out_message = "Passwords do not match";
        return false;
    }
    std::vector<User> users = load_users(USERS_PATH);
    for (auto& u : users) {
        if (u.username == username) {
            out_message = "Username already exists";
            return false;
        }
    }
    std::string salt = generate_salt_hex(16);
    std::string hash = sha256_hex(salt + password);
    User nu{username, salt, hash};
    users.push_back(nu);
    if (!save_users(USERS_PATH, users)) {
        out_message = "Failed to save user";
        return false;
    }
    out_message = "Registration successful";
    return true;
}

bool login_user(const std::string& username,
                const std::string& password,
                std::string& out_message) {
    std::vector<User> users = load_users(USERS_PATH);
    for (auto& u : users) {
        if (u.username == username) {
            std::string h = sha256_hex(u.salt + password);
            if (h == u.hash) {
                save_session(SESSION_PATH, username);
                out_message = "Welcome " + username;
                return true;
            } else {
                out_message = "Invalid username or password";
                return false;
            }
        }
    }
    out_message = "Invalid username or password";
    return false;
}
