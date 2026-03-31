// cpp_tools/file_content_searcher.cpp
#include <iostream>
#include <fstream>
#include <string>
#include <vector>

void print_usage() {
    std::cerr << "[CPP TOOL USAGE] file_content_searcher.exe <file_path> <search_string>" << std::endl;
}

int main(int argc, char* argv[]) {
    // --- 1. Argument Validation ---
    if (argc != 3) {
        std::cerr << "[CPP TOOL ERROR] Invalid number of arguments." << std::endl;
        print_usage();
        return 1;
    }

    std::string file_path = argv[1];
    std::string search_string = argv[2];

    if (search_string.empty()) {
        std::cerr << "[CPP TOOL ERROR] Search string cannot be empty." << std::endl;
        print_usage();
        return 1;
    }

    // --- 2. File Reading and Searching ---
    std::ifstream file_stream(file_path);
    if (!file_stream.is_open()) {
        std::cerr << "[CPP TOOL ERROR] Failed to open file: " << file_path << std::endl;
        return 1;
    }

    std::string line;
    long long line_number = 0;
    std::vector<long long> found_lines;

    while (std::getline(file_stream, line)) {
        line_number++;
        // Use std::string::find to search for the substring
        if (line.find(search_string) != std::string::npos) {
            found_lines.push_back(line_number);
        }
    }

    file_stream.close();

    // --- 3. Output Results ---
    if (found_lines.empty()) {
        std::cout << "[CPP INFO] Search string '" << search_string << "' not found in file: " << file_path << std::endl;
    } else {
        std::cout << "[CPP INFO] Found " << found_lines.size() << " occurrence(s) of '" << search_string << "' in file: " << file_path << std::endl;
        for (const auto& ln : found_lines) {
            std::cout << "  - Found on line: " << ln << std::endl;
        }
    }

    return 0;
}
