#pragma once
#include <string>
#include <map>

std::string aliases_file_path(const std::string& username);
std::map<std::string, std::string> load_aliases(const std::string& username);
bool save_aliases(const std::string& username, const std::map<std::string, std::string>& aliases);
bool set_alias(const std::string& username, const std::string& friend_name,
               const std::string& alias, std::string& out_message);
std::string get_alias(const std::string& username, const std::string& friend_name);
std::string display_name(const std::string& username, const std::string& friend_name);
