#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>

namespace fs = std::filesystem;

static bool has_ext(const std::string& s, const std::string& ext) {
    return s.size() >= ext.size() && s.compare(s.size() - ext.size(), ext.size(), ext) == 0;
}
static std::string mime_of(const std::string& p) {
    if (has_ext(p, ".html")) return "text/html; charset=utf-8";
    if (has_ext(p, ".css")) return "text/css";
    if (has_ext(p, ".js")) return "application/javascript";
    if (has_ext(p, ".svg")) return "image/svg+xml";
    if (has_ext(p, ".mp4")) return "video/mp4";
    return "application/octet-stream";
}

static void handle_client(int fd, fs::path root_dir) {
    char buf[4096];
    ssize_t n = recv(fd, buf, sizeof(buf) - 1, 0);
    if (n <= 0) { close(fd); return; }
    buf[n] = '\0';
    std::istringstream iss(buf);
    std::string method, path;
    iss >> method >> path;
    if (path == "/" || path.empty()) path = "/index.html";
    auto qpos = path.find('?');
    if (qpos != std::string::npos) path = path.substr(0, qpos);
    while (!path.empty() && path[0] == '/') path.erase(0, 1);

    fs::path target = fs::weakly_canonical(root_dir / path);
    if (target.string().find(fs::canonical(root_dir).string()) != 0 || !fs::is_regular_file(target)) {
        std::string r = "HTTP/1.1 404 Not Found\r\nContent-Length: 9\r\n\r\nNot Found";
        send(fd, r.data(), r.size(), 0);
        close(fd);
        return;
    }

    std::ifstream ifs(target, std::ios::binary | std::ios::ate);
    auto sz = ifs.tellg();
    ifs.seekg(0);
    std::ostringstream hdr;
    hdr << "HTTP/1.1 200 OK\r\nContent-Type: " << mime_of(target.string())
        << "\r\nContent-Length: " << sz << "\r\nConnection: close\r\n\r\n";
    auto hs = hdr.str();
    send(fd, hs.data(), hs.size(), 0);

    char fbuf[65536];
    while (ifs.read(fbuf, sizeof(fbuf)) || ifs.gcount() > 0) {
        send(fd, fbuf, ifs.gcount(), 0);
    }
    close(fd);
}

int main(int argc, char** argv) {
    int port = argc > 1 ? std::stoi(argv[1]) : 8099;
    fs::path root_dir = argc > 2 ? fs::path(argv[2]) : fs::current_path();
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
    std::cout << "AuraDrop C++17 Native Server listening on port " << port << "\n";
    while (true) {
        int cfd = accept(srv, nullptr, nullptr);
        if (cfd >= 0) std::thread(handle_client, cfd, root_dir).detach();
    }
}
