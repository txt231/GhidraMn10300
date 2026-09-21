typedef unsigned int uint32_t;
typedef unsigned long long uint64_t;

typedef struct {
    uint32_t a;
    uint32_t b;
    uint32_t c;
} triple_u32;

__attribute__((noinline)) uint32_t add2(uint32_t a, uint32_t b)
{
    return a + b;
}

__attribute__((noinline)) uint64_t add64(uint64_t a, uint64_t b)
{
    return a + b;
}

__attribute__((noinline)) uint32_t add4(uint32_t a, uint32_t b,
                                         uint32_t c, uint32_t d)
{
    return a + b + c + d;
}

__attribute__((noinline)) const uint32_t *return_pointer(const uint32_t *p)
{
    return p + 1;
}

__attribute__((noinline)) triple_u32 make_triple(uint32_t a, uint32_t b,
                                                  uint32_t c)
{
    triple_u32 result = { a, b, c };
    return result;
}

__attribute__((noinline)) uint32_t call_add4(uint32_t x)
{
    return add4(x, 2, 3, 4);
}
