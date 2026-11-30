#pragma once
#include <string>
#include <vector>

struct SearchResult {
    std::string friend_name;
    std::string date;
    std::string sender;
    std::string snippet;   // highlighted text
    std::string raw_line;
};

std::string to_lower_copy(const std::string& s);
std::string highlight_match(const std::string& text, const std::string& keyword);
std::vector<SearchResult> search_logs(const std::string& username, const std::string& keyword);
std::string format_search_result(const SearchResult& r);
