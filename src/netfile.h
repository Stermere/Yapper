/* netfile.h - a network as a file: named arrays of integers, the layout docs/DATA.md gives. The
 * trainers write one, the build turns it into C, and nothing here knows a network's shape, so a
 * new shape needs no new format. Standard C alone, since the build's converter compiles it on the
 * host. */
#ifndef NETFILE_H
#define NETFILE_H

#include <stdbool.h>
#include <stdint.h>

#define NETFILE_NAME 32 /* bytes of a name, the C name the engine is built with */

typedef struct NetArray {
    char name[NETFILE_NAME];
    int width;      /* bytes a value: 2 (i16) or 4 (i32) */
    uint32_t count; /* values */
    const void *values;
} NetArray;

bool netfile_write(const char *path, const NetArray *arrays, int count);

/* Every array of the file at `path`, at most `most`, their values allocated: the count read, or -1
 * with the reason printed. */
int netfile_read(const char *path, NetArray *arrays, int most);

void netfile_free(NetArray *arrays, int count);

/* The array called `name`, if it holds `count` values `width` bytes wide, else NULL. */
const void *netfile_find(const NetArray *arrays, int count, const char *name, int width,
                         uint32_t values);

#endif
