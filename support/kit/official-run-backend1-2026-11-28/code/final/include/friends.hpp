#pragma once
#include <string>
#include <vector>

struct FriendEntry {
    std::string user;
    std::string status; // "online" or "offline"
};

std::string friends_file_path(const std::string& username);
std::vector<FriendEntry> load_friends(const std::string& username);
bool save_friends(const std::string& username, const std::vector<FriendEntry>& friends);
bool add_friend(const std::string& username, const std::string& friend_name, std::string& out_message);
bool remove_friend(const std::string& username, const std::string& friend_name, std::string& out_message);
