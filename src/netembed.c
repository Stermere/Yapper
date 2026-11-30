/* netembed.c - the build's converter: a network file of netfile.h as a C header of its arrays,
 * which the engine includes, so the binary carries its networks and reads no file to play. Built
 * for the host by the Makefile and never part of the engine. A file it cannot read stops the build,
 * since an engine built without its network still plays, badly, and says nothing. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "netfile.c"

#define MOST_ARRAYS 64

static bool c_name(const char *name) {
    for (const char *c = name; *c; c++) {
        const bool letter = (*c >= 'A' && *c <= 'Z') || (*c >= 'a' && *c <= 'z') || *c == '_';
        if (!letter && !(c > name && *c >= '0' && *c <= '9')) {
            return false;
        }
    }
    return *name != 0;
}

static bool write_header(FILE *out, const char *from, const NetArray *arrays, int count) {
    fprintf(out, "/* Made by netembed from %s. Do not edit: the file is the network. */\n", from);
    fprintf(out, "#include <stdint.h>\n\n");
    for (int a = 0; a < count; a++) {
        const NetArray *array = &arrays[a];
        fprintf(out, "static const int%d_t %s[] = {\n", array->width * 8, array->name);
        for (uint32_t i = 0; i < array->count; i++) {
            const long x = array->width == 2 ? (long)((const int16_t *)array->values)[i]
                                             : (long)((const int32_t *)array->values)[i];
            fprintf(out, "%s%ld,%s", i % 24 == 0 ? "    " : "", x,
                    i % 24 == 23 || i + 1 == array->count ? "\n" : "");
        }
        fprintf(out, "};\n\n");
    }
    return !ferror(out);
}

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "usage: netembed <network file> <header>\n");
        return 2;
    }
    static NetArray arrays[MOST_ARRAYS];
    const int count = netfile_read(argv[1], arrays, MOST_ARRAYS);
    if (count < 0) {
        return 1;
    }
    for (int a = 0; a < count; a++) {
        if (!c_name(arrays[a].name)) {
            fprintf(stderr, "%s: array %d is not named as C names things\n", argv[1], a);
            return 1;
        }
    }
    /* Written aside and moved into place, so a build stopped halfway leaves no header that make
     * would take as done. */
    char temp[4096];
    snprintf(temp, sizeof(temp), "%s.part", argv[2]);
    FILE *out = fopen(temp, "wb");
    if (!out) {
        fprintf(stderr, "cannot write %s\n", temp);
        return 1;
    }
    const bool ok = write_header(out, argv[1], arrays, count);
    if (fclose(out) != 0 || !ok) {
        fprintf(stderr, "cannot write %s\n", temp);
        remove(temp);
        return 1;
    }
    remove(argv[2]);
    if (rename(temp, argv[2]) != 0) {
        fprintf(stderr, "cannot write %s\n", argv[2]);
        return 1;
    }
    netfile_free(arrays, count);
    return 0;
}
