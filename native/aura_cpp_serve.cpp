#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/socket.h>
#include <unistd.h>
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

namespace fs = std::filesystem;

static bool has_ext(const std::string& s, const std::string& ext) {
    return s.size() >= ext.size() && s.compare(s.size() - ext.size(), ext.size(), ext) == 0;
}

static std::string mime_of(const std::string& p) {
    std::string low = p;
    std::transform(low.begin(), low.end(), low.begin(), ::tolower);
    if (has_ext(low, ".html")) return "text/html; charset=utf-8";
    if (has_ext(low, ".css")) return "text/css; charset=utf-8";
    if (has_ext(low, ".js")) return "application/javascript; charset=utf-8";
    if (has_ext(low, ".svg")) return "image/svg+xml";
    if (has_ext(low, ".json")) return "application/json; charset=utf-8";
    if (has_ext(low, ".png")) return "image/png";
    if (has_ext(low, ".jpg") || has_ext(low, ".jpeg")) return "image/jpeg";
    if (has_ext(low, ".mp4")) return "video/mp4";
    if (has_ext(low, ".webm")) return "video/webm";
    if (has_ext(low, ".mp3")) return "audio/mpeg";
    return "application/octet-stream";
}

static std::string json_escape(const std::string& s) {
    std::string out;
    for (char c : s) {
        if (c == '"') out += "\\\"";
        else if (c == '\\') out += "\\\\";
        else out += c;
    }
    return out;
}

static std::string url_decode(const std::string& s) {
    std::string out;
    for (size_t i = 0; i < s.size(); ++i) {
        if (s[i] == '%' && i + 2 < s.size()) {
            int v = std::stoi(s.substr(i + 1, 2), nullptr, 16);
            out += static_cast<char>(v);
            i += 2;
        } else if (s[i] == '+') {
            out += ' ';
        } else {
            out += s[i];
        }
    }
    return out;
}

static void send_str(int fd, int code, const std::string& ctype, const std::string& body) {
    std::ostringstream hdr;
    hdr << "HTTP/1.1 " << code << " OK\r\nContent-Type: " << ctype
        << "\r\nContent-Length: " << body.size()
        << "\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n";
    auto h = hdr.str();
    send(fd, h.data(), h.size(), 0);
    send(fd, body.data(), body.size(), 0);
}

static void handle_client(int fd, fs::path web_dir, fs::path share_dir, int port) {
    int one = 1;
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));

    std::string req;
    char buf[8192];
    ssize_t n = recv(fd, buf, sizeof(buf), 0);
    if (n <= 0) { close(fd); return; }
    req.assign(buf, n);

    auto hdr_end = req.find("\r\n\r\n");
    std::string hdr_part = hdr_end != std::string::npos ? req.substr(0, hdr_end) : req;
    std::istringstream iss(hdr_part);
    std::string method, raw_url;
    iss >> method >> raw_url;

    std::string path = raw_url, query;
    auto qpos = raw_url.find('?');
    if (qpos != std::string::npos) {
        path = raw_url.substr(0, qpos);
        query = raw_url.substr(qpos + 1);
    }

    if (method == "GET" && (path == "/j" || path == "/go")) {
        std::string r = "HTTP/1.1 302 Found\r\nLocation: /\r\nContent-Length: 0\r\n\r\n";
        send(fd, r.data(), r.size(), 0);
        close(fd);
        return;
    }

    if (method == "GET" && path == "/api/ping") {
        send_str(fd, 200, "application/json", "{\"ok\":true,\"engine\":\"C++17\"}");
        close(fd);
        return;
    }

    if (method == "GET" && path == "/api/info") {
        std::ostringstream js;
        js << "{\"ok\":true,\"device\":\"C++17 Native\",\"platform\":\"cpp-native\",\"ip\":\"127.0.0.1\",\"port\":" << port
           << ",\"pin_required\":false,\"authenticated\":true,\"peer_count\":1,\"cpp_accelerated\":true,\"recommended_tier\":\"pro\",\"stats\":{\"transferred_human\":\"0 B\"}}";
        send_str(fd, 200, "application/json", js.str());
        close(fd);
        return;
    }

    if (method == "GET" && path == "/api/files") {
        std::ostringstream js;
        js << "{\"ok\":true,\"dir\":\"\",\"items\":[";
        bool first = true;
        if (fs::exists(share_dir)) {
            for (const auto& e : fs::directory_iterator(share_dir)) {
                std::string name = e.path().filename().string();
                if (!name.empty() && name[0] == '.') continue;
                bool is_d = e.is_directory();
                uintmax_t sz = is_d ? 0 : fs::file_size(e.path());
                if (!first) js << ",";
                first = false;
                js << "{\"name\":\"" << json_escape(name) << "\",\"path\":\"" << json_escape(name)
                   << "\",\"is_dir\":" << (is_d ? "true" : "false") << ",\"size\":" << sz
                   << ",\"size_human\":\"" << sz << " B\",\"mime\":\"" << (is_d ? "inode/directory" : mime_of(name)) << "\"}";
            }
        }
        js << "]}";
        send_str(fd, 200, "application/json", js.str());
        close(fd);
        return;
    }

    if (method == "POST" && path == "/api/upload") {
        size_t clen = 0;
        std::string fname = "upload.bin";
        std::istringstream hss(hdr_part);
        std::string line;
        while (std::getline(hss, line)) {
            std::string low = line;
            std::transform(low.begin(), low.end(), low.begin(), ::tolower);
            if (low.rfind("content-length:", 0) == 0) clen = std::stoull(line.substr(15));
            if (low.rfind("x-file-name:", 0) == 0) {
                fname = fs::path(url_decode(line.substr(12))).filename().string();
                while (!fname.empty() && (fname.front() == ' ' || fname.front() == '\t')) fname.erase(0, 1);
                while (!fname.empty() && (fname.back() == '\r' || fname.back() == ' ')) fname.pop_back();
            }
        }
        fs::create_directories(share_dir);
        std::ofstream ofs(share_dir / fname, std::ios::binary);
        size_t written = 0;
        if (hdr_end != std::string::npos) {
            std::string body_start = req.substr(hdr_end + 4);
            size_t take = std::min(clen, body_start.size());
            ofs.write(body_start.data(), take);
            written += take;
        }
        while (written < clen) {
            ssize_t r = recv(fd, buf, std::min(sizeof(buf), clen - written), 0);
            if (r <= 0) break;
            ofs.write(buf, r);
            written += r;
        }
        send_str(fd, 200, "application/json", "{\"ok\":true,\"engine\":\"C++17\"}");
        close(fd);
        return;
    }

    if (method == "GET" && path == "/api/download") {
        std::string pval;
        auto ppos = query.find("path=");
        if (ppos != std::string::npos) {
            pval = query.substr(ppos + 5);
            auto amp = pval.find('&');
            if (amp != std::string::npos) pval = pval.substr(0, amp);
            pval = fs::path(url_decode(pval)).filename().string();
        }
        fs::path target = share_dir / pval;
        if (!fs::is_regular_file(target)) {
            send_str(fd, 404, "text/plain", "Not Found");
            close(fd);
            return;
        }
        std::ifstream ifs(target, std::ios::binary | std::ios::ate);
        auto sz = ifs.tellg();
        ifs.seekg(0);
        std::ostringstream h;
        h << "HTTP/1.1 200 OK\r\nContent-Type: " << mime_of(target.string())
          << "\r\nContent-Length: " << sz << "\r\nConnection: close\r\n\r\n";
        auto hs = h.str();
        send(fd, hs.data(), hs.size(), 0);
        char fbuf[65536];
        while (ifs.read(fbuf, sizeof(fbuf)) || ifs.gcount() > 0) send(fd, fbuf, ifs.gcount(), 0);
        close(fd);
        return;
    }

    // Serve static web UI
    if (path == "/" || path.empty()) path = "/index.html";
    if (path == "/downloads") path = "/downloads.html";
    if (path == "/games") path = "/games.html";
    if (path == "/guest") path = "/guest.html";
    while (!path.empty() && path[0] == '/') path.erase(0, 1);

    fs::path target = fs::weakly_canonical(web_dir / path);
    if (target.string().find(fs::canonical(web_dir).string()) != 0 || !fs::is_regular_file(target)) {
        send_str(fd, 404, "text/plain", "Not Found");
        close(fd);
        return;
    }
    std::ifstream ifs(target, std::ios::binary | std::ios::ate);
    auto sz = ifs.tellg();
    ifs.seekg(0);
    std::ostringstream h;
    h << "HTTP/1.1 200 OK\r\nContent-Type: " << mime_of(target.string())
      << "\r\nContent-Length: " << sz << "\r\nConnection: close\r\n\r\n";
    auto hs = h.str();
    send(fd, hs.data(), hs.size(), 0);
    char fbuf[65536];
    while (ifs.read(fbuf, sizeof(fbuf)) || ifs.gcount() > 0) send(fd, fbuf, ifs.gcount(), 0);
    close(fd);
}

int main(int argc, char** argv) {
    int port = argc > 1 ? std::stoi(argv[1]) : 8090;
    fs::path web_dir = argc > 2 ? fs::path(argv[2]) : (fs::current_path() / "web");
    fs::path share_dir = argc > 3 ? fs::path(argv[3]) : (fs::current_path() / "AuraDrop_Shared");
    fs::create_directories(share_dir);

    int srv = socket(AF_INET, SOCK_STREAM, 0);
    int opt = 1;
    setsockopt(srv, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = INADDR_ANY;
    addr.sin_port = htons(port);
    if (bind(srv, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) != 0 || listen(srv, 128) != 0) {
        std::cerr << "Bind failed\n";
        return 1;
    }
    std::cout << "AuraDrop C++17 Full Server LIVE on port " << port << "\n";
    while (true) {
        int cfd = accept(srv, nullptr, nullptr);
        if (cfd >= 0) std::thread(handle_client, cfd, web_dir, share_dir, port).detach();
    }
}
