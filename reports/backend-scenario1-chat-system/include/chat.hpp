#pragma once
#include <string>
#include <vector>

std::string history_file_path(const std::string& user, const std::string& friend_name);
std::string iso8601_now();
std::vector<std::string> load_bot_replies();
std::string next_bot_reply(size_t& index);
void append_history(const std::string& user, const std::string& friend_name,
                    const std::string& sender, const std::string& text);
std::vector<std::string> read_history_lines(const std::string& user,
                                            const std::string& friend_name);
bool clear_history(const std::string& user, const std::string& friend_name);
std::vector<std::string> history_page(const std::vector<std::string>& lines, int page, int per_page = 10);
