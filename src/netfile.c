/* netfile.c - reads and writes the network files of netfile.h. Every value is written byte by byte,
 * little-endian, so a file reads the same on any host. */
#include "netfile.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define NETFILE_VERSION 1

static const char NetMagic[4] = {'Y', 'N', 'E', 'T'};

static void put_u32(unsigned char *at, uint32_t x) {
    for (int i = 0; i < 4; i++) {
        at[i] = (unsigned char)(x >> (8 * i));
    }
}

static uint32_t get_u32(const unsigned char *at) {
    return (uint32_t)at[0] | (uint32_t)at[1] << 8 | (uint32_t)at[2] << 16 | (uint32_t)at[3] << 24;
}

bool netfile_write(const char *path, const NetArray *arrays, int count) {
    FILE *out = fopen(path, "wb");
    if (!out) {
        fprintf(stderr, "cannot write %s\n", path);
        return false;
    }
    unsigned char head[12];
    memcpy(head, NetMagic, 4);
    put_u32(head + 4, NETFILE_VERSION);
    put_u32(head + 8, (uint32_t)count);
    bool ok = fwrite(head, 1, sizeof(head), out) == sizeof(head);
    for (int a = 0; ok && a < count; a++) {
        const NetArray *array                 = &arrays[a];
        unsigned char entry[NETFILE_NAME + 8] = {0};
        const size_t length                   = strlen(array->name);
        if (length == 0 || length >= NETFILE_NAME || (array->width != 2 && array->width != 4)) {
            fprintf(stderr, "%s: array %d cannot be written\n", path, a);
            ok = false;
            break;
        }
        memcpy(entry, array->name, length);
        put_u32(entry + NETFILE_NAME, (uint32_t)array->width);
        put_u32(entry + NETFILE_NAME + 4, array->count);
        const size_t bytes   = (size_t)array->count * (size_t)array->width;
        unsigned char *block = malloc(bytes ? bytes : 1);
        if (!block) {
            ok = false;
            break;
        }
        for (uint32_t i = 0; i < array->count; i++) {
            const uint32_t x = array->width == 2
                                   ? (uint32_t)(uint16_t)((const int16_t *)array->values)[i]
                                   : (uint32_t)((const int32_t *)array->values)[i];
            for (int k = 0; k < array->width; k++) {
                block[(size_t)i * (size_t)array->width + (size_t)k] = (unsigned char)(x >> (8 * k));
            }
        }
        ok = fwrite(entry, 1, sizeof(entry), out) == sizeof(entry) &&
             fwrite(block, 1, bytes, out) == bytes;
        free(block);
    }
    if (fclose(out) != 0 || !ok) {
        fprintf(stderr, "cannot write %s\n", path);
        return false;
    }
    return true;
}

static unsigned char *read_all(const char *path, size_t *size) {
    FILE *in = fopen(path, "rb");
    if (!in) {
        return NULL;
    }
    size_t capacity = 1 << 20, used = 0;
    unsigned char *bytes = malloc(capacity);
    while (bytes) {
        used += fread(bytes + used, 1, capacity - used, in);
        if (used < capacity) {
            break;
        }
        capacity *= 2;
        unsigned char *more = realloc(bytes, capacity);
        if (!more) {
            free(bytes);
        }
        bytes = more;
    }
    if (ferror(in)) {
        free(bytes);
        bytes = NULL;
    }
    fclose(in);
    *size = used;
    return bytes;
}

int netfile_read(const char *path, NetArray *arrays, int most) {
    size_t size         = 0;
    unsigned char *file = read_all(path, &size);
    if (!file) {
        fprintf(stderr, "cannot read %s\n", path);
        return -1;
    }
    /* A clone without git LFS holds a few lines of text where each network should be. */
    static const char Pointer[] = "version https://git-lfs";
    if (size >= sizeof(Pointer) - 1 && memcmp(file, Pointer, sizeof(Pointer) - 1) == 0) {
        fprintf(stderr, "%s is a git LFS pointer, not the network: run `git lfs pull`\n", path);
        free(file);
        return -1;
    }
    if (size < 12 || memcmp(file, NetMagic, 4) != 0 || get_u32(file + 4) != NETFILE_VERSION) {
        fprintf(stderr, "%s is not a network file of version %d\n", path, NETFILE_VERSION);
        free(file);
        return -1;
    }
    const uint32_t count = get_u32(file + 8);
    size_t at            = 12;
    int read             = 0;
    bool ok              = count <= (uint32_t)most;
    for (uint32_t a = 0; ok && a < count; a++) {
        NetArray *array = &arrays[read];
        if (size - at < NETFILE_NAME + 8 || memchr(file + at, 0, NETFILE_NAME) == NULL ||
            file[at] == 0) {
            ok = false;
            break;
        }
        memcpy(array->name, file + at, NETFILE_NAME);
        array->width = (int)get_u32(file + at + NETFILE_NAME);
        array->count = get_u32(file + at + NETFILE_NAME + 4);
        at += NETFILE_NAME + 8;
        const size_t bytes = (size_t)array->count * (size_t)array->width;
        if ((array->width != 2 && array->width != 4) ||
            bytes / (size_t)array->width != array->count || size - at < bytes) {
            ok = false;
            break;
        }
        void *values = malloc(bytes ? bytes : 1);
        if (!values) {
            ok = false;
            break;
        }
        for (uint32_t i = 0; i < array->count; i++) {
            const unsigned char *v = file + at + (size_t)i * (size_t)array->width;
            if (array->width == 2) {
                ((int16_t *)values)[i] = (int16_t)(uint16_t)(v[0] | v[1] << 8);
            } else {
                ((int32_t *)values)[i] = (int32_t)get_u32(v);
            }
        }
        array->values = values;
        at += bytes;
        read++;
    }
    free(file);
    if (!ok || at != size) {
        fprintf(stderr, "%s: %s\n", path,
                count > (uint32_t)most ? "more arrays than expected" : "damaged network file");
        netfile_free(arrays, read);
        return -1;
    }
    return read;
}

void netfile_free(NetArray *arrays, int count) {
    for (int a = 0; a < count; a++) {
        free((void *)(uintptr_t)arrays[a].values);
        arrays[a].values = NULL;
    }
}

const void *netfile_find(const NetArray *arrays, int count, const char *name, int width,
                         uint32_t values) {
    for (int a = 0; a < count; a++) {
        if (strcmp(arrays[a].name, name) == 0) {
            return arrays[a].width == width && arrays[a].count == values ? arrays[a].values : NULL;
        }
    }
    return NULL;
}
