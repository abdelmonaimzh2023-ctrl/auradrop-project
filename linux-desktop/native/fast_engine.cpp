#include <cstdint>
#include <cstddef>

extern "C" {

void aurafast_xor_stream(const uint8_t* key32, const uint8_t* in_buf, uint8_t* out_buf, size_t len) {
    uint64_t k0 = 0, k1 = 0, k2 = 0, k3 = 0;
    for (int i = 0; i < 8; ++i) {
        k0 = (k0 << 8) | key32[i];
        k1 = (k1 << 8) | key32[8 + i];
        k2 = (k2 << 8) | key32[16 + i];
        k3 = (k3 << 8) | key32[24 + i];
    }
    for (size_t i = 0; i < len; ++i) {
        uint64_t x = k0 ^ (i * 0x9E3779B97F4A7C15ULL) ^ k1;
        x ^= (x >> 30);
        x *= 0xbf58476d1ce4e5b9ULL;
        x ^= (x >> 27);
        x *= 0x94d049bb133111ebULL;
        x ^= (x >> 31);
        out_buf[i] = in_buf[i] ^ static_cast<uint8_t>((x ^ k2 ^ k3) & 0xFF);
    }
}

uint64_t aurafast_checksum(const uint8_t* data, size_t len) {
    uint64_t h = 14695981039346656037ULL;
    for (size_t i = 0; i < len; ++i) {
        h ^= data[i];
        h *= 1099511628211ULL;
    }
    return h;
}

uint32_t aurafast_crc32(const uint8_t* data, size_t len) {
    uint32_t crc = 0xFFFFFFFFU;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int j = 0; j < 8; ++j) {
            uint32_t mask = -(crc & 1U);
            crc = (crc >> 1) ^ (0xEDB88320U & mask);
        }
    }
    return ~crc;
}

}
