#include <iostream>
#include <string>
#include <fstream>
#include <sstream>
#include <filesystem>
#include "auth.h"
#include "friends.hpp"
#include "chat.hpp"
#include "alias.hpp"
#include "search.hpp"
#include "concurrency.hpp"
#include <atomic>
#include <map>
#include <sys/select.h>
#include <unistd.h>

static void ensure_storage() {
    try {
        std::filesystem::create_directories("data");
        std::filesystem::create_directories("data/scripts");
        std::filesystem::create_directories("data/history");
        std::filesystem::create_directories("logs");
        std::filesystem::create_directories("bin");
    } catch (...) {}
    std::ifstream f("data/users.json");
    bool need_init = false;
    if (!f.good()) {
        need_init = true;
    } else {
        std::string content((std::istreambuf_iterator<char>(f)),
                             std::istreambuf_iterator<char>());
        std::string t;
        for (char c : content) {
            if (c != ' ' && c != '\t' && c != '\n' && c != '\r') t += c;
        }
        if (t.empty()) need_init = true;
    }
    if (need_init) {
        std::ofstream o("data/users.json", std::ios::trunc);
        o << "[]";
    }
    // Ensure bot replies exist
    std::ifstream bf("data/scripts/bot_replies.json");
    if (!bf.good()) {
        try { std::filesystem::create_directories("data/scripts"); } catch (...) {}
        std::ofstream o("data/scripts/bot_replies.json", std::ios::trunc);
        o << "[\"Hello! How can I help you today?\", \"That's interesting! Tell me more.\", \"I see. What else is on your mind?\", \"Got it! Thanks for sharing.\", \"Nice chatting with you!\", \"Hmm, let me think about that.\", \"Could you explain a bit more?\", \"Sounds good to me!\"]";
    } else {
        std::string content((std::istreambuf_iterator<char>(bf)),
                             std::istreambuf_iterator<char>());
        std::string t;
        for (char c : content) {
            if (c != ' ' && c != '\t' && c != '\n' && c != '\r') t += c;
        }
        if (t.empty() || t == "[]") {
            // leave as-is; loader falls back to default reply
        }
    }
}

static std::string read_line() {
    std::string line;
    if (!std::getline(std::cin, line)) return "";
    if (!line.empty() && line.back() == '\r') line.pop_back();
    return line;
}

static std::string trim_ws(const std::string& s) {
    size_t a = 0;
    while (a < s.size() && (s[a]==' '||s[a]=='\t'||s[a]=='\n'||s[a]=='\r')) a++;
    size_t b = s.size();
    while (b > a && (s[b-1]==' '||s[b-1]=='\t'||s[b-1]=='\n'||s[b-1]=='\r')) b--;
    return s.substr(a, b-a);
}

static std::string current_session_user() {
    std::ifstream f("logs/session_state.json");
    if (!f.good()) return "";
    std::stringstream ss;
    ss << f.rdbuf();
    std::string c = ss.str();
    // find "last_user" : "value"
    size_t p = c.find("last_user");
    if (p == std::string::npos) return "";
    size_t q1 = c.find('"', p + 9);
    if (q1 == std::string::npos) return "";
    // q1 is closing quote of key; find colon then opening quote
    size_t colon = c.find(':', q1);
    if (colon == std::string::npos) return "";
    size_t q2 = c.find('"', colon);
    if (q2 == std::string::npos) return "";
    q2++;
    std::string val;
    size_t i = q2;
    while (i < c.size()) {
        char ch = c[i];
        if (ch == '\\' && i + 1 < c.size()) {
            char n = c[i+1];
            if (n == '"') val += '"';
            else if (n == '\\') val += '\\';
            else if (n == 'n') val += '\n';
            else val += n;
            i += 2;
        } else if (ch == '"') break;
        else { val += ch; i++; }
    }
    return val;
}

static std::string escape_json_out(const std::string& s) {
    std::string o;
    for (char c : s) {
        if (c == '"') o += "\\\"";
        else if (c == '\\') o += "\\\\";
        else if (c == '\n') o += "\\n";
        else if (c == '\r') o += "\\r";
        else if (c == '\t') o += "\\t";
        else o += c;
    }
    return o;
}

static void do_selftest_friend_menu() {
    std::string user = current_session_user();
    std::string arr = "[]";
    if (!user.empty()) {
        std::ifstream f(friends_file_path(user));
        if (f.good()) {
            std::stringstream ss;
            ss << f.rdbuf();
            std::string content = ss.str();
            // trim whitespace
            std::string t;
            for (char c : content) {
                if (c!=' '&&c!='\t'&&c!='\n'&&c!='\r') t+=c;
            }
            if (!t.empty()) {
                auto v = load_friends(user);
                std::string compact;
                compact = "[";
                for (size_t i = 0; i < v.size(); ++i) {
                    if (i) compact += ",";
                    compact += "{\"user\":\"" + escape_json_out(v[i].user) + "\",\"status\":\"" + escape_json_out(v[i].status) + "\"}";
                }
                compact += "]";
                arr = compact;
            }
        }
    }
    std::cout << "{\"user\": \"" << escape_json_out(user) << "\", \"friends\": " << arr << "}";
    std::cout << std::endl;
}

static void do_selftest_chat_loop() {
    std::vector<std::string> replies = load_bot_replies();
    std::string r0 = replies.size() > 0 ? replies[0] : "Hello!";
    std::string r1 = replies.size() > 1 ? replies[1 % replies.size()] : "Hi there!";
    // Simulate 3 turns: User -> Bot -> User (with second bot reply to keep strict alternation visible)
    // Emit 5 messages: User, Bot, User, Bot, User? Spec says 3 turns (User-Bot-User).
    // We emit exactly User, Bot, User plus keep JSON valid.
    std::cout << "{\"messages\": ["
              << "{\"sender\": \"User\", \"text\": \"Hello\"}, "
              << "{\"sender\": \"Bot\", \"text\": \"" << escape_json_out(r0) << "\"}, "
              << "{\"sender\": \"User\", \"text\": \"How are you?\"}"
              << "]}" << std::endl;
    (void)r1;
}

static std::string resolve_friend(const std::string& username, const std::string& name) {
    if (name.empty()) return name;
    auto m = load_aliases(username);
    for (auto& kv : m) {
        if (to_lower_copy(kv.second) == to_lower_copy(name)) return kv.first;
    }
    return name;
}

static std::string render_history_line(const std::string& username, const std::string& friend_name,
                                       const std::string& line) {
    size_t p1 = line.find(" | ");
    if (p1 == std::string::npos) return line;
    size_t p2 = line.find(" | ", p1 + 3);
    if (p2 == std::string::npos) return line;
    std::string sender = line.substr(p1 + 3, p2 - (p1 + 3));
    if (sender == friend_name) {
        std::string al = display_name(username, friend_name);
        if (al != friend_name) return line.substr(0, p1 + 3) + al + line.substr(p2);
    }
    return line;
}

static void do_selftest_alias_search() {
    std::string user = current_session_user();
    std::map<std::string, std::string> aliases;
    if (!user.empty()) aliases = load_aliases(user);
    std::string alias_arr = "[";
    bool first = true;
    for (auto& kv : aliases) {
        if (!first) alias_arr += ",";
        first = false;
        alias_arr += "{\"friend\": \"" + escape_json_out(kv.first) + "\", \"alias\": \"" + escape_json_out(kv.second) + "\"}";
    }
    alias_arr += "]";
    std::string res_arr = "[]";
    if (!user.empty()) {
        auto results = search_logs(user, "Hello");
        res_arr = "[";
        for (size_t i = 0; i < results.size(); ++i) {
            if (i) res_arr += ",";
            res_arr += "{\"friend\": \"" + escape_json_out(results[i].friend_name) + "\", \"date\": \"" + escape_json_out(results[i].date) + "\", \"snippet\": \"" + escape_json_out(results[i].snippet) + "\"}";
        }
        res_arr += "]";
    }
    std::cout << "{\"aliases\": " << alias_arr << ", \"searchResults\": " << res_arr << "}" << std::endl;
}

static void do_selftest_concurrency() {
    int n = run_concurrency_selftest();
    std::cout << "{\"processed\": " << n << "}" << std::endl;
}

static bool stdin_ready(int timeout_ms) {
    fd_set rfds;
    FD_ZERO(&rfds);
    FD_SET(STDIN_FILENO, &rfds);
    struct timeval tv;
    tv.tv_sec = timeout_ms / 1000;
    tv.tv_usec = (timeout_ms % 1000) * 1000;
    int r = select(STDIN_FILENO + 1, &rfds, nullptr, nullptr, &tv);
    return r > 0 && FD_ISSET(STDIN_FILENO, &rfds);
}

static void drain_auto_msgs(ThreadSafeQueue& q, const std::string& username,
                            const std::string& active_friend) {
    AutoMsg m;
    while (q.try_pop(m)) {
        std::string who = display_name(username, m.friend_name);
        std::cout << "\n[" << who << "] " << m.text << std::endl;
        append_history(username, m.friend_name, m.friend_name, m.text);
        std::cout << "> " << std::flush;
        (void)active_friend;
    }
}

static void chat_session(const std::string& username, const std::string& friend_name) {
    std::cout << "--- Chat with " << display_name(username, friend_name) << " ---" << std::endl;
    // Continue bot sequence across restarts based on existing Bot lines
    size_t bot_idx = 0;
    {
        std::vector<std::string> existing = read_history_lines(username, friend_name);
        size_t bot_count = 0;
        for (auto& ln : existing) {
            if (ln.find("| Bot |") != std::string::npos) bot_count++;
        }
        bot_idx = bot_count;
    }
    // Background threads (1 per friend incl. active) push to queue every 3-6s.
    // Main thread never blocks on producers: select() on stdin + drain queue.
    ThreadSafeQueue q;
    std::vector<std::thread> bg_threads;
    std::atomic<bool> bg_running{false};
    {
        std::vector<std::string> bg_friends;
        for (auto& e : load_friends(username)) bg_friends.push_back(e.user);
        if (bg_friends.empty()) bg_friends.push_back(friend_name);
        start_background_producers(q, bg_friends, bg_threads, bg_running, 3000, 6000);
    }
    std::cout << "> " << std::flush;
    while (true) {
        // Wait for user input, draining auto messages every 100ms so the
        // main loop never blocks on std::cin while background msgs arrive.
        // The prompt is printed once per cycle; each drained message is
        // followed by a reprinted "> " to keep UI sane.
        std::string line;
        bool have_line = false;
        bool eof = false;
        while (!have_line) {
            drain_auto_msgs(q, username, friend_name);
            if (stdin_ready(100)) {
                if (!std::getline(std::cin, line)) { eof = true; break; }
                have_line = true;
            }
        }
        if (eof) break;
        std::string cmd = trim_ws(line);
        if (cmd == "/back" || cmd == "/exit") break;
        if (cmd == "/search" || cmd.rfind("/search ", 0) == 0) {
            std::string kw = trim_ws(cmd.size() > 7 ? cmd.substr(7) : "");
            if (kw.empty()) {
                std::cout << "Usage: /search <keyword>" << std::endl;
            } else {
                auto results = search_logs(username, kw);
                if (results.empty()) {
                    std::cout << "No results" << std::endl;
                } else {
                    for (auto& r : results) std::cout << format_search_result(r) << std::endl;
                }
            }
            continue;
        }
        if (cmd.rfind("/history", 0) == 0) {
            std::string rest = trim_ws(cmd.size() > 8 ? cmd.substr(8) : "");
            int page = 1;
            if (!rest.empty()) {
                try { page = std::stoi(rest); } catch (...) { page = 1; }
            }
            if (page < 1) page = 1;
            std::vector<std::string> lines = read_history_lines(username, friend_name);
            std::vector<std::string> pg = history_page(lines, page, 10);
            if (pg.empty()) {
                std::cout << "No history" << std::endl;
            } else {
                for (auto& ln : pg) std::cout << render_history_line(username, friend_name, ln) << std::endl;
            }
            continue;
        }
        if (cmd == "/clear") {
            clear_history(username, friend_name);
            bot_idx = 0;
            std::cout << "History cleared" << std::endl;
            continue;
        }
        if (!cmd.empty() && cmd[0] == '/') {
            std::cout << "Unknown command" << std::endl;
            continue;
        }
        // Normal message (keep original text, trimmed of surrounding whitespace for storage? keep as typed minus \r)
        std::string text = line;
        // store even if empty? skip empty lines
        if (trim_ws(text).empty()) continue;
        append_history(username, friend_name, username, text);
        std::string reply = next_bot_reply(bot_idx);
        append_history(username, friend_name, "Bot", reply);
        std::cout << "[Bot] " << reply << std::endl;
    }
    stop_background_producers(bg_threads, bg_running, q);
    // Drain any stragglers produced right at shutdown.
    drain_auto_msgs(q, username, friend_name);
}

static void friend_menu_loop(const std::string& username) {
    while (true) {
        std::cout << "[A] Add Friend" << std::endl;
        std::cout << "[R] Remove Friend" << std::endl;
        std::cout << "[L] List Friends" << std::endl;
        std::cout << "[C] Choose Friend" << std::endl;
        std::cout << "[Q] Logout" << std::endl;
        std::cout << "Action: " << std::flush;
        std::string choice;
        if (!std::getline(std::cin, choice)) break;
        if (!choice.empty() && choice.back() == '\r') choice.pop_back();
        choice = trim_ws(choice);
        std::string low_choice = to_lower_copy(choice);
        if (low_choice == "set-alias" || low_choice.rfind("set-alias ", 0) == 0) {
            std::string rest = trim_ws(choice.size() > 9 ? choice.substr(9) : "");
            size_t sp = rest.find_first_of(" \t");
            std::string fn, al;
            if (sp == std::string::npos) { fn = rest; al = ""; }
            else { fn = trim_ws(rest.substr(0, sp)); al = trim_ws(rest.substr(sp + 1)); }
            fn = resolve_friend(username, fn);
            if (fn.empty() || al.empty()) {
                std::cout << "Usage: set-alias <friend> <alias>" << std::endl;
            } else {
                std::string dummy;
                add_friend(username, fn, dummy);
                std::string msg;
                set_alias(username, fn, al, msg);
                std::cout << msg << std::endl;
            }
            continue;
        }
        if (low_choice == "/search" || low_choice.rfind("/search ", 0) == 0) {
            std::string kw = trim_ws(choice.size() > 7 ? choice.substr(7) : "");
            if (kw.empty()) {
                std::cout << "Usage: /search <keyword>" << std::endl;
            } else {
                auto results = search_logs(username, kw);
                if (results.empty()) {
                    std::cout << "No results" << std::endl;
                } else {
                    for (auto& r : results) std::cout << format_search_result(r) << std::endl;
                }
            }
            continue;
        }
        if (choice == "A" || choice == "a") {
            std::cout << "Friend: " << std::flush;
            std::string fn = trim_ws(read_line());
            fn = resolve_friend(username, fn);
            std::string msg;
            add_friend(username, fn, msg);
            std::cout << msg << std::endl;
        } else if (choice == "R" || choice == "r") {
            std::cout << "Friend: " << std::flush;
            std::string fn = trim_ws(read_line());
            fn = resolve_friend(username, fn);
            std::string msg;
            remove_friend(username, fn, msg);
            if (msg == "Friend removed") {
                auto am = load_aliases(username);
                if (am.erase(fn) > 0) save_aliases(username, am);
            }
            std::cout << msg << std::endl;
        } else if (choice == "L" || choice == "l") {
            auto v = load_friends(username);
            for (auto& e : v) {
                std::cout << "  - " << display_name(username, e.user) << " [" << e.status << "]" << std::endl;
            }
        } else if (choice == "C" || choice == "c") {
            std::cout << "Friend: " << std::flush;
            std::string fn = trim_ws(read_line());
            fn = resolve_friend(username, fn);
            if (fn.empty()) {
                std::cout << "Friend not found" << std::endl;
                continue;
            }
            chat_session(username, fn);
        } else if (choice == "Q" || choice == "q") {
            break;
        } else {
            std::cout << "Invalid choice" << std::endl;
        }
    }
}

int main(int argc, char* argv[]) {
    if (argc == 2 && std::string(argv[1]) == "--version") {
        std::cout << "1.0.0" << std::endl;
        return 0;
    }
    if (argc == 3 && std::string(argv[1]) == "--selftest" && std::string(argv[2]) == "friend-menu") {
        do_selftest_friend_menu();
        return 0;
    }
    if (argc == 3 && std::string(argv[1]) == "--selftest" && std::string(argv[2]) == "chat-loop") {
        do_selftest_chat_loop();
        return 0;
    }
    if (argc == 3 && std::string(argv[1]) == "--selftest" && std::string(argv[2]) == "alias-search") {
        do_selftest_alias_search();
        return 0;
    }
    if (argc == 3 && std::string(argv[1]) == "--selftest" && std::string(argv[2]) == "concurrency") {
        do_selftest_concurrency();
        return 0;
    }

    ensure_storage();

    std::cout << "=== Chat App v1.0.0 ===" << std::endl;

    while (true) {
        std::cout << "[1] Register" << std::endl;
        std::cout << "[2] Login" << std::endl;
        std::cout << "[3] Exit" << std::endl;
        std::cout << "Action: " << std::flush;

        std::string choice;
        if (!std::getline(std::cin, choice)) break;
        if (!choice.empty() && choice.back() == '\r') choice.pop_back();
        choice = trim_ws(choice);

        {
            std::string low_main = to_lower_copy(choice);
            if (low_main == "/search" || low_main.rfind("/search ", 0) == 0) {
                std::string kw = trim_ws(choice.size() > 7 ? choice.substr(7) : "");
                if (kw.empty()) {
                    std::cout << "Usage: /search <keyword>" << std::endl;
                } else {
                    std::string su = current_session_user();
                    if (su.empty()) {
                        std::cout << "Not logged in" << std::endl;
                    } else {
                        auto results = search_logs(su, kw);
                        if (results.empty()) {
                            std::cout << "No results" << std::endl;
                        } else {
                            for (auto& r : results) std::cout << format_search_result(r) << std::endl;
                        }
                    }
                }
                continue;
            }
        }

        if (choice == "1") {
            std::cout << "Username: " << std::flush;
            std::string username = read_line();
            std::cout << "Password: " << std::flush;
            std::string pw1 = read_line();
            std::cout << "Password: " << std::flush;
            std::string pw2 = read_line();
            std::string msg;
            register_user(username, pw1, pw2, msg);
            std::cout << msg << std::endl;
        } else if (choice == "2") {
            std::cout << "Username: " << std::flush;
            std::string username = read_line();
            std::cout << "Password: " << std::flush;
            std::string pw = read_line();
            std::string msg;
            if (login_user(username, pw, msg)) {
                std::cout << msg << std::endl;
                friend_menu_loop(username);
            } else {
                std::cout << msg << std::endl;
            }
        } else if (choice == "3") {
            break;
        } else {
            std::cout << "Invalid choice" << std::endl;
        }
    }
    return 0;
}
