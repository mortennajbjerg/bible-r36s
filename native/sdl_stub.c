/* Link-time stub for libSDL2-2.0.so.0.  Only used so the compiler knows the
   symbol names; at runtime the real SDL2 shipped with the firmware is used. */
#include "sdl_min.h"

int SDL_Init(uint32_t f) { (void)f; return 0; }
void SDL_Quit(void) {}
const char *SDL_GetError(void) { return ""; }
int SDL_SetHint(const char *n, const char *v) { (void)n; (void)v; return 0; }
int SDL_GetCurrentDisplayMode(int d, SDL_DisplayMode *m) { (void)d; (void)m; return -1; }
SDL_Window *SDL_CreateWindow(const char *t, int x, int y, int w, int h, uint32_t f) { (void)t; (void)x; (void)y; (void)w; (void)h; (void)f; return 0; }
void SDL_DestroyWindow(SDL_Window *w) { (void)w; }
SDL_Renderer *SDL_CreateRenderer(SDL_Window *w, int i, uint32_t f) { (void)w; (void)i; (void)f; return 0; }
void SDL_DestroyRenderer(SDL_Renderer *r) { (void)r; }
int SDL_RenderSetLogicalSize(SDL_Renderer *r, int w, int h) { (void)r; (void)w; (void)h; return 0; }
int SDL_SetRenderDrawColor(SDL_Renderer *r, uint8_t a, uint8_t b, uint8_t c, uint8_t d) { (void)r; (void)a; (void)b; (void)c; (void)d; return 0; }
int SDL_RenderClear(SDL_Renderer *r) { (void)r; return 0; }
void SDL_RenderPresent(SDL_Renderer *r) { (void)r; }
SDL_Texture *SDL_CreateTexture(SDL_Renderer *r, uint32_t f, int a, int w, int h) { (void)r; (void)f; (void)a; (void)w; (void)h; return 0; }
int SDL_UpdateTexture(SDL_Texture *t, const void *r, const void *p, int pitch) { (void)t; (void)r; (void)p; (void)pitch; return 0; }
int SDL_RenderCopy(SDL_Renderer *r, SDL_Texture *t, const void *s, const void *d) { (void)r; (void)t; (void)s; (void)d; return 0; }
void SDL_DestroyTexture(SDL_Texture *t) { (void)t; }
int SDL_PollEvent(SDL_Event *e) { (void)e; return 0; }
void SDL_Delay(uint32_t ms) { (void)ms; }
