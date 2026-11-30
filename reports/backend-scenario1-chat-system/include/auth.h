#pragma once
#include <string>
#include <vector>

struct User {
    std::string username;
    std::string salt;
    std::string hash;
};

std::string sha256_hex(const std::string& input);
std::string generate_salt_hex(std::size_t num_bytes = 16);

std::vector<User> load_users(const std::string& path);
bool save_users(const std::string& path, const std::vector<User>& users);
bool save_session(const std::string& path, const std::string& username);

bool register_user(const std::string& username,
                   const std::string& password,
                   const std::string& password_confirm,
                   std::string& out_message);

bool login_user(const std::string& username,
                const std::string& password,
                std::string& out_message);
