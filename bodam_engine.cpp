// IK Bodam - C++ Engine (IK Technology)
// Commands: PING | CLEAN | INTENT | CALC   (text stdin se aata hai)
// Build:  clang++ -O2 -std=c++17 bodam_engine.cpp -o bodam_engine
#include <iostream>
#include <string>
#include <iterator>
#include <cctype>
#include <cmath>
#include <sstream>
#include <iomanip>
using namespace std;

static string lower(string s) {
    for (auto &c : s) c = (char)tolower((unsigned char)c);
    return s;
}

static string clean(const string &s) {
    string o;
    bool sp = false;
    for (char c : s) {
        if (isspace((unsigned char)c)) { sp = true; continue; }
        if (sp && !o.empty()) o += ' ';
        sp = false;
        o += c;
    }
    return o;
}

static string strip(string s, const string &chars) {
    while (!s.empty() && chars.find(s.back()) != string::npos) s.pop_back();
    size_t i = 0;
    while (i < s.size() && chars.find(s[i]) != string::npos) i++;
    return s.substr(i);
}

static bool has(const string &s, const char *k) { return s.find(k) != string::npos; }

static bool isMath(const string &s) {
    const string ok = "0123456789.+-*/%^() ";
    bool digit = false, op = false;
    for (char c : s) {
        if (ok.find(c) == string::npos) return false;
        if (isdigit((unsigned char)c)) digit = true;
        if (string("+-*/%^").find(c) != string::npos) op = true;
    }
    return digit && op;
}

static string intent(const string &raw) {
    string l = strip(lower(clean(raw)), " ?!.=");
    const char *greets[] = {"hi", "hii", "hello", "helo", "hey", "namaste", "salam", "yo"};
    for (auto g : greets) if (l == g) return "GREET";
    if (l == "time" || has(l, "time kya") || has(l, "kitne baje") || has(l, "what time") ||
        has(l, "time batao") || has(l, "current time")) return "TIME";
    if (l == "date" || has(l, "aaj ki date") || has(l, "date kya") || has(l, "tarikh") ||
        has(l, "what is the date") || has(l, "today date")) return "DATE";
    if (l == "clear" || l == "clear chat" || l == "new chat" || l == "chat saaf karo") return "CLEAR";
    if (isMath(l)) return "MATH";
    return "CHAT";
}

// ---- Calculator (recursive descent) ----
struct Parser {
    string s; size_t i = 0; bool ok = true;
    void ws() { while (i < s.size() && isspace((unsigned char)s[i])) i++; }
    double expr() {
        double v = term();
        for (;;) {
            ws();
            if (i < s.size() && (s[i] == '+' || s[i] == '-')) {
                char op = s[i++]; double r = term();
                v = (op == '+') ? v + r : v - r;
            } else break;
        }
        return v;
    }
    double term() {
        double v = power();
        for (;;) {
            ws();
            if (i < s.size() && (s[i] == '*' || s[i] == '/' || s[i] == '%')) {
                char op = s[i++]; double r = power();
                if (op == '*') v *= r;
                else if (r == 0) { ok = false; return 0; }
                else if (op == '/') v /= r;
                else v = fmod(v, r);
            } else break;
        }
        return v;
    }
    double power() {
        double b = unary(); ws();
        if (i < s.size() && s[i] == '^') { i++; return pow(b, power()); }
        return b;
    }
    double unary() {
        ws();
        if (i < s.size() && s[i] == '-') { i++; return -unary(); }
        if (i < s.size() && s[i] == '+') { i++; return unary(); }
        return primary();
    }
    double primary() {
        ws();
        if (i < s.size() && s[i] == '(') {
            i++; double v = expr(); ws();
            if (i < s.size() && s[i] == ')') i++; else ok = false;
            return v;
        }
        size_t st = i;
        while (i < s.size() && (isdigit((unsigned char)s[i]) || s[i] == '.')) i++;
        if (st == i) { ok = false; return 0; }
        try { return stod(s.substr(st, i - st)); } catch (...) { ok = false; return 0; }
    }
};

static string calc(const string &e) {
    Parser p; p.s = strip(e, " ?!.=");
    double v = p.expr(); p.ws();
    if (!p.ok || p.i != p.s.size() || std::isnan(v) || std::isinf(v)) return "ERR";
    ostringstream o;
    if (fabs(v - llround(v)) < 1e-9 && fabs(v) < 1e15) o << llround(v);
    else o << setprecision(10) << v;
    return o.str();
}

int main(int argc, char **argv) {
    if (argc < 2) { cout << "ERR" << endl; return 1; }
    string cmd = argv[1];
    if (cmd == "PING") { cout << "PONG" << endl; return 0; }
    string in((istreambuf_iterator<char>(cin)), istreambuf_iterator<char>());
    if (cmd == "CLEAN") cout << clean(in);
    else if (cmd == "INTENT") cout << intent(in);
    else if (cmd == "CALC") cout << calc(in);
    else cout << "ERR";
    cout << endl;
    return 0;
}
