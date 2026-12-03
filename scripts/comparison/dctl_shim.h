// Host shim for compiling a DaVinci Resolve DCTL file as C++.
//
// Original glue code of this repository (MIT). It defines the built-ins of the
// DCTL language (qualifiers, vector types, math functions, UI parameter
// declarations) so that an unmodified .dctl file can be included after this
// header. It contains no code of any DCTL.
//
// Every DEFINE_UI_PARAMS declaration becomes a global variable that holds the
// default written in the DCTL file, and the declaration is recorded in a
// registry so that the host can list, set, and reset the parameters by name.
#pragma once

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

// ---------------------------------------------------------------- qualifiers
#define __DEVICE__ static inline
#define __CONSTANT__ static const
#define __CONSTANTREF__ const
#define __PRIVATE__
#define __TEXTURE__ const void*
#define __TEXTURE2D__ const void*
#define __INLINE__ inline
#define __ARGS__
#define __STRUCT__
#define DEVICE_IS_CPU 1

// -------------------------------------------------------------- vector types
struct float2 {
  float x, y;
};
struct float3 {
  float x, y, z;
};
struct float4 {
  float x, y, z, w;
};

static inline float2 make_float2(float x, float y) { return float2{x, y}; }
static inline float3 make_float3(float x, float y, float z) { return float3{x, y, z}; }
static inline float4 make_float4(float x, float y, float z, float w) {
  return float4{x, y, z, w};
}

#define DCTL_VEC_BINOP(op)                                                               \
  static inline float2 operator op(float2 a, float2 b) { return {a.x op b.x, a.y op b.y}; } \
  static inline float2 operator op(float2 a, float b) { return {a.x op b, a.y op b}; }     \
  static inline float2 operator op(float a, float2 b) { return {a op b.x, a op b.y}; }     \
  static inline float3 operator op(float3 a, float3 b) {                                 \
    return {a.x op b.x, a.y op b.y, a.z op b.z};                                         \
  }                                                                                      \
  static inline float3 operator op(float3 a, float b) {                                  \
    return {a.x op b, a.y op b, a.z op b};                                               \
  }                                                                                      \
  static inline float3 operator op(float a, float3 b) {                                  \
    return {a op b.x, a op b.y, a op b.z};                                               \
  }                                                                                      \
  static inline float4 operator op(float4 a, float4 b) {                                 \
    return {a.x op b.x, a.y op b.y, a.z op b.z, a.w op b.w};                             \
  }                                                                                      \
  static inline float4 operator op(float4 a, float b) {                                  \
    return {a.x op b, a.y op b, a.z op b, a.w op b};                                     \
  }                                                                                      \
  static inline float4 operator op(float a, float4 b) {                                  \
    return {a op b.x, a op b.y, a op b.z, a op b.w};                                     \
  }                                                                                      \
  static inline float2& operator op##=(float2& a, float2 b) { return a = a op b; }       \
  static inline float2& operator op##=(float2& a, float b) { return a = a op b; }        \
  static inline float3& operator op##=(float3& a, float3 b) { return a = a op b; }       \
  static inline float3& operator op##=(float3& a, float b) { return a = a op b; }        \
  static inline float4& operator op##=(float4& a, float4 b) { return a = a op b; }       \
  static inline float4& operator op##=(float4& a, float b) { return a = a op b; }

DCTL_VEC_BINOP(+)
DCTL_VEC_BINOP(-)
DCTL_VEC_BINOP(*)
DCTL_VEC_BINOP(/)
#undef DCTL_VEC_BINOP

static inline float2 operator-(float2 a) { return {-a.x, -a.y}; }
static inline float3 operator-(float3 a) { return {-a.x, -a.y, -a.z}; }
static inline float4 operator-(float4 a) { return {-a.x, -a.y, -a.z, -a.w}; }

// ------------------------------------------------------------ math built-ins
#define DCTL_MATH1(name, fn) \
  static inline float dctl_host_##name(float a) { return fn(a); }
#define DCTL_MATH2(name, fn) \
  static inline float dctl_host_##name(float a, float b) { return fn(a, b); }

DCTL_MATH1(_fabs, std::fabs)
DCTL_MATH1(_sqrtf, std::sqrt)
DCTL_MATH1(_cbrtf, std::cbrt)
DCTL_MATH1(_expf, std::exp)
DCTL_MATH1(_exp2f, std::exp2)
DCTL_MATH1(_logf, std::log)
DCTL_MATH1(_log2f, std::log2)
DCTL_MATH1(_log10f, std::log10)
DCTL_MATH1(_sinf, std::sin)
DCTL_MATH1(_cosf, std::cos)
DCTL_MATH1(_tanf, std::tan)
DCTL_MATH1(_asinf, std::asin)
DCTL_MATH1(_acosf, std::acos)
DCTL_MATH1(_atanf, std::atan)
DCTL_MATH1(_sinhf, std::sinh)
DCTL_MATH1(_coshf, std::cosh)
DCTL_MATH1(_tanhf, std::tanh)
DCTL_MATH1(_floor, std::floor)
DCTL_MATH1(_floorf, std::floor)
DCTL_MATH1(_ceil, std::ceil)
DCTL_MATH1(_ceilf, std::ceil)
DCTL_MATH1(_round, std::round)
DCTL_MATH1(_truncf, std::trunc)
DCTL_MATH2(_powf, std::pow)
DCTL_MATH2(_fmaxf, std::fmax)
DCTL_MATH2(_fminf, std::fmin)
DCTL_MATH2(_fmod, std::fmod)
DCTL_MATH2(_fmodf, std::fmod)
DCTL_MATH2(_atan2f, std::atan2)
DCTL_MATH2(_hypotf, std::hypot)
DCTL_MATH2(_fdimf, std::fdim)
DCTL_MATH2(_copysignf, std::copysign)
DCTL_MATH2(_fremainder, std::remainder)
#undef DCTL_MATH1
#undef DCTL_MATH2
#define _fabs dctl_host__fabs
#define _sqrtf dctl_host__sqrtf
#define _cbrtf dctl_host__cbrtf
#define _expf dctl_host__expf
#define _exp2f dctl_host__exp2f
#define _logf dctl_host__logf
#define _log2f dctl_host__log2f
#define _log10f dctl_host__log10f
#define _sinf dctl_host__sinf
#define _cosf dctl_host__cosf
#define _tanf dctl_host__tanf
#define _asinf dctl_host__asinf
#define _acosf dctl_host__acosf
#define _atanf dctl_host__atanf
#define _sinhf dctl_host__sinhf
#define _coshf dctl_host__coshf
#define _tanhf dctl_host__tanhf
#define _floor dctl_host__floor
#define _floorf dctl_host__floorf
#define _ceil dctl_host__ceil
#define _ceilf dctl_host__ceilf
#define _round dctl_host__round
#define _truncf dctl_host__truncf
#define _powf dctl_host__powf
#define _fmaxf dctl_host__fmaxf
#define _fminf dctl_host__fminf
#define _fmod dctl_host__fmod
#define _fmodf dctl_host__fmodf
#define _atan2f dctl_host__atan2f
#define _hypotf dctl_host__hypotf
#define _fdimf dctl_host__fdimf
#define _copysignf dctl_host__copysignf
#define _fremainder dctl_host__fremainder

static inline float _exp10f(float a) { return std::pow(10.0f, a); }
static inline float _fmaf(float a, float b, float c) { return std::fma(a, b, c); }
static inline float _clampf(float a, float lo, float hi) {
  return std::fmin(std::fmax(a, lo), hi);
}
static inline float _saturatef(float a) { return _clampf(a, 0.0f, 1.0f); }
static inline float _mix(float a, float b, float t) { return a + (b - a) * t; }

// ------------------------------------------------------- UI parameter registry
namespace dctl_host {

struct Param {
  std::string name;
  std::string label;
  char kind;  // 'f' float, 'i' int, 'b' check box, 'c' combo box
  float* f;
  int* i;
  double default_value;
  std::vector<std::string> ids;  // combo box option identifiers
  std::string declaration;       // text after the type argument, as written
};

inline std::vector<Param>& registry() {
  static std::vector<Param> params;
  return params;
}

inline std::vector<std::string> first_brace_group(const char* text) {
  std::vector<std::string> out;
  const char* a = std::strchr(text, '{');
  const char* b = a ? std::strchr(a, '}') : nullptr;
  if (!a || !b) return out;
  std::string item;
  for (const char* p = a + 1; p <= b; ++p) {
    if (*p == ',' || p == b) {
      size_t s = item.find_first_not_of(" \t");
      size_t e = item.find_last_not_of(" \t");
      if (s != std::string::npos) out.push_back(item.substr(s, e - s + 1));
      item.clear();
    } else {
      item.push_back(*p);
    }
  }
  return out;
}

struct Register {
  Register(const char* name, const char* label, char kind, float* f, int* i,
           const char* declaration) {
    Param p;
    p.name = name;
    p.label = label;
    p.kind = kind;
    p.f = f;
    p.i = i;
    p.default_value = f ? (double)*f : (double)*i;
    p.declaration = declaration;
    if (kind == 'c') p.ids = first_brace_group(declaration);
    registry().push_back(p);
  }
};

}  // namespace dctl_host

#define DCTL_HOST_CAT_(a, b) a##b
#define DCTL_HOST_CAT(a, b) DCTL_HOST_CAT_(a, b)
#define DCTL_HOST_FIRST_(a, ...) a
#define DCTL_HOST_FIRST(...) DCTL_HOST_FIRST_(__VA_ARGS__, 0)

#define DCTL_HOST_FLOAT_PARAM(name, label, kind, ...)                 \
  static float name = (float)(DCTL_HOST_FIRST(__VA_ARGS__));          \
  static dctl_host::Register DCTL_HOST_CAT(dctl_host_reg_, name)(     \
      #name, #label, kind, &name, nullptr, #__VA_ARGS__);
#define DCTL_HOST_INT_PARAM(name, label, kind, ...)                   \
  static int name = (int)(DCTL_HOST_FIRST(__VA_ARGS__));              \
  static dctl_host::Register DCTL_HOST_CAT(dctl_host_reg_, name)(     \
      #name, #label, kind, nullptr, &name, #__VA_ARGS__);

#define DCTL_HOST_DCTLUI_SLIDER_FLOAT(name, label, ...) \
  DCTL_HOST_FLOAT_PARAM(name, label, 'f', __VA_ARGS__)
#define DCTL_HOST_DCTLUI_VALUE_BOX(name, label, ...) \
  DCTL_HOST_FLOAT_PARAM(name, label, 'f', __VA_ARGS__)
#define DCTL_HOST_DCTLUI_SLIDER_INT(name, label, ...) \
  DCTL_HOST_INT_PARAM(name, label, 'i', __VA_ARGS__)
#define DCTL_HOST_DCTLUI_CHECK_BOX(name, label, ...) \
  DCTL_HOST_INT_PARAM(name, label, 'b', __VA_ARGS__)
#define DCTL_HOST_DCTLUI_COMBO_BOX(name, label, ...) \
  DCTL_HOST_INT_PARAM(name, label, 'c', __VA_ARGS__)

#define DEFINE_UI_PARAMS(name, label, type, ...) \
  DCTL_HOST_CAT(DCTL_HOST_, type)(name, label, __VA_ARGS__)
#define DEFINE_UI_TOOLTIP(...)
