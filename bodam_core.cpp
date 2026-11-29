// BODAM 10.6 C++ core helper: trims and normalizes incoming text whitespace.
// This is a lightweight preprocessing module, not a standalone language model.
#include <iostream>
#include <string>
#include <cctype>

int main() {
    std::string input, output;
    bool pending_space = false;
    while (std::getline(std::cin, input)) {
        for (unsigned char ch : input) {
            if (std::isspace(ch)) {
                pending_space = !output.empty();
            } else {
                if (pending_space) output.push_back(' ');
                output.push_back(static_cast<char>(ch));
                pending_space = false;
            }
        }
        pending_space = !output.empty();
    }
    std::cout << output << '\n';
    return 0;
}
