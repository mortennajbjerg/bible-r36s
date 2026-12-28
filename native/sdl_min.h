/* Minimal SDL2 declarations – avoids needing SDL2 headers at build time.
   The binary links against the device's libSDL2-2.0.so.0 at runtime. */
#ifndef SDL_MIN_H
#define SDL_MIN_H

#include <stdint.h>

typedef struct SDL_Window SDL_Window;
typedef struct SDL_Renderer SDL_Renderer;
typedef struct SDL_Texture SDL_Texture;

typedef struct { uint32_t format; int w, h, refresh_rate; void *driverdata; } SDL_DisplayMode;

typedef union {
    uint32_t type;
    void *padding_ptr; /* matches SDL2's 8-byte alignment (sizeof stays 56) */
    uint8_t padding[56];
    struct {
        uint32_t type, timestamp, windowID;
        uint8_t state, repeat, pad2, pad3;
        int32_t scancode, sym;
        uint16_t mod;
        uint32_t unused;
    } key;
} SDL_Event;

/* SDL_Event type constants */
#define SDL_QUIT_EVENT   0x100
#define SDL_KEYDOWN_EVENT 0x300
#define SDL_KEYUP_EVENT   0x301

#define SDL_INIT_VIDEO 0x00000020u

#define SDL_WINDOW_FULLSCREEN_DESKTOP 0x00001001u

#define SDL_RENDERER_SOFTWARE   0x00000001u
#define SDL_RENDERER_ACCELERATED 0x00000002u
#define SDL_RENDERER_PRESENTVSYNC 0x00000004u

#define SDL_PIXELFORMAT_ARGB8888 0x16362004u
#define SDL_TEXTUREACCESS_STREAMING 1

/* Key codes (SDLK_*) */
#define KEY_RETURN    13
#define KEY_ESCAPE    27
#define KEY_BACKSPACE 8
#define KEY_TAB       9
#define KEY_SPACE     32
#define KEY_UP        0x40000052
#define KEY_DOWN      0x40000051
#define KEY_RIGHT     0x4000004F
#define KEY_LEFT      0x40000050
#define KEY_PAGEUP    0x4000004B
#define KEY_PAGEDOWN  0x4000004E
#define KEY_HOME      0x4000004A
#define KEY_END       0x4000004D

int SDL_Init(uint32_t flags);
void SDL_Quit(void);
const char *SDL_GetError(void);
int SDL_SetHint(const char *name, const char *value);
int SDL_GetCurrentDisplayMode(int displayIndex, SDL_DisplayMode *mode);
SDL_Window *SDL_CreateWindow(const char *title, int x, int y, int w, int h, uint32_t flags);
void SDL_DestroyWindow(SDL_Window *window);
SDL_Renderer *SDL_CreateRenderer(SDL_Window *window, int index, uint32_t flags);
void SDL_DestroyRenderer(SDL_Renderer *renderer);
int SDL_RenderSetLogicalSize(SDL_Renderer *renderer, int w, int h);
int SDL_SetRenderDrawColor(SDL_Renderer *renderer, uint8_t r, uint8_t g, uint8_t b, uint8_t a);
int SDL_RenderClear(SDL_Renderer *renderer);
void SDL_RenderPresent(SDL_Renderer *renderer);
SDL_Texture *SDL_CreateTexture(SDL_Renderer *renderer, uint32_t format, int access, int w, int h);
int SDL_UpdateTexture(SDL_Texture *texture, const void *rect, const void *pixels, int pitch);
int SDL_RenderCopy(SDL_Renderer *renderer, SDL_Texture *texture, const void *srcrect, const void *dstrect);
void SDL_DestroyTexture(SDL_Texture *texture);
int SDL_PollEvent(SDL_Event *event);
void SDL_Delay(uint32_t ms);

#endif
