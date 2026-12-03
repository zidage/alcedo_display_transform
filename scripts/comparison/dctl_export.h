// Exported C interface of a DCTL host library.
//
// Original glue code of this repository (MIT). Include it after dctl_shim.h and
// after the DCTL file. The DCTL must define
//   float3 transform(int p_Width, int p_Height, int p_X, int p_Y,
//                    float p_R, float p_G, float p_B)
#pragma once

#if defined(_WIN32)
#define DCTL_HOST_API extern "C" __declspec(dllexport)
#else
#define DCTL_HOST_API extern "C" __attribute__((visibility("default")))
#endif

namespace dctl_host {

inline Param* find_param(const char* name) {
  for (Param& p : registry())
    if (p.name == name) return &p;
  return nullptr;
}

inline void assign(Param& p, double v) {
  if (p.f)
    *p.f = (float)v;
  else
    *p.i = (int)v;
}

}  // namespace dctl_host

// Restores every UI parameter to the default written in the DCTL file.
DCTL_HOST_API void dctl_reset(void) {
  for (dctl_host::Param& p : dctl_host::registry()) dctl_host::assign(p, p.default_value);
}

// Sets a UI parameter. `value` is a number, or the identifier of a combo box
// option. Returns 0 on success, 1 for an unknown parameter, 2 for a bad value.
DCTL_HOST_API int dctl_set(const char* name, const char* value) {
  dctl_host::Param* p = dctl_host::find_param(name);
  if (!p) return 1;
  for (size_t k = 0; k < p->ids.size(); ++k) {
    if (p->ids[k] == value) {
      dctl_host::assign(*p, (double)k);
      return 0;
    }
  }
  char* end = nullptr;
  double v = std::strtod(value, &end);
  if (end == value || *end != '\0') return 2;
  if (p->kind == 'c' && (v < 0 || v >= (double)p->ids.size())) return 2;
  dctl_host::assign(*p, v);
  return 0;
}

// Writes one line per UI parameter:
//   name <TAB> kind <TAB> default <TAB> current <TAB> label <TAB> declaration
// Returns the length needed (without the terminator).
DCTL_HOST_API int dctl_describe(char* buffer, int size) {
  std::string out;
  char num[64];
  for (const dctl_host::Param& p : dctl_host::registry()) {
    out += p.name + "\t" + std::string(1, p.kind) + "\t";
    std::snprintf(num, sizeof num, "%.9g", p.default_value);
    out += std::string(num) + "\t";
    std::snprintf(num, sizeof num, "%.9g", p.f ? (double)*p.f : (double)*p.i);
    out += std::string(num) + "\t" + p.label + "\t" + p.declaration + "\n";
  }
  if (buffer && size > 0) {
    std::snprintf(buffer, (size_t)size, "%s", out.c_str());
  }
  return (int)out.size();
}

// Applies the DCTL transform to `count` RGB float triplets. The pixels are
// presented to the DCTL as an image of `width` columns.
DCTL_HOST_API void dctl_apply(const float* in, float* out, int64_t count, int width,
                              int threads) {
  if (width < 1) width = 1;
  const int height = (int)((count + width - 1) / width);
  auto run = [=](int64_t begin, int64_t end) {
    for (int64_t k = begin; k < end; ++k) {
      float3 v = transform(width, height, (int)(k % width), (int)(k / width), in[3 * k],
                           in[3 * k + 1], in[3 * k + 2]);
      out[3 * k] = v.x;
      out[3 * k + 1] = v.y;
      out[3 * k + 2] = v.z;
    }
  };
  if (threads < 1) threads = 1;
  if (threads == 1 || count < 4096) {
    run(0, count);
    return;
  }
  std::vector<std::thread> pool;
  const int64_t step = (count + threads - 1) / threads;
  for (int64_t begin = 0; begin < count; begin += step)
    pool.emplace_back(run, begin, begin + step < count ? begin + step : count);
  for (std::thread& t : pool) t.join();
}
