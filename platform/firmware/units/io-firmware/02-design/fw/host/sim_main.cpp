// iob_sim: the IOB simulator for SW-ORC and tests (FW-IO-R18). The same firmware core as the target, a plant +
// hardware-block model underneath, the ICD-06 §6.3 JSON-lines protocol on stdin/stdout.
//
//   iob_sim              virtual clock: time moves only with {"op":"sim","path":"advance","args":{"s":1.5}}
//   iob_sim --realtime   wall clock, 1 kHz ticks (what a SW-ORC driver sees from the real board)
//
// Sim-only op (refused by the target build, never feeds the host watchdog):
//   {"id":1,"op":"sim","path":"advance","args":{"s":2.5}}            run 2.5 s of ticks, then reply
//   {"id":2,"op":"sim","path":"input","args":{"name":"cts_vac_ok","value":false}}   force a census input
//   {"id":3,"op":"sim","path":"release","args":{"name":"cts_vac_ok"}}
//   {"id":4,"op":"sim","path":"param","args":{"name":"dock_state","value":1}}       plant / fault injection
//   {"id":5,"op":"sim","path":"state"}                                               plant state
// Plane: MCORE-53 (FW-IO).
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include <string>

#include "device.h"
#include "sim_hal.h"

using namespace iob;

namespace {

struct Ctx {
  SimHal* hal;
  Device* dev;
};

void flush(SimHal& hal) {
  for (auto& l : hal.lines()) {
    fwrite(l.data(), 1, l.size(), stdout);
    fputc('\n', stdout);
  }
  hal.lines().clear();
  fflush(stdout);
}

void run_ms(Ctx& c, long ms) {
  for (long i = 0; i < ms; ++i) {
    c.hal->step_ms();
    c.dev->tick();
    if (!c.hal->lines().empty()) flush(*c.hal);
  }
}

bool sim_op(Device& d, long id, const char* op, const JsonDoc& doc, void* vctx) {
  if (strcmp(op, "sim") != 0) return false;
  Ctx& c = *static_cast<Ctx*>(vctx);
  const char* path = doc.str(doc.get(0, "path"));
  int args = doc.get(0, "args");
  const char* name = doc.str(doc.get(args, "name"));
  double v = 0;
  bool b = false;
  if (!path) { d.reply_err(id, Err::E_BADREQ, "sim: path"); return true; }
  if (!strcmp(path, "advance")) {
    if (!doc.num(doc.get(args, "s"), v) || v < 0 || v > 3600) { d.reply_err(id, Err::E_RANGE, "args.s 0..3600"); return true; }
    flush(*c.hal);
    run_ms(c, static_cast<long>(v * 1000 + 0.5));
    d.reply_ok_value_num(id, c.hal->now_ms());
    return true;
  }
  if (!strcmp(path, "input")) {
    if (!name || !doc.boolean(doc.get(args, "value"), b) || !c.hal->force_input(name, b)) { d.reply_err(id, Err::E_PATH, "args.name (census input), args.value bool"); return true; }
    d.reply_ok_raw(id, "true");
    return true;
  }
  if (!strcmp(path, "release")) {
    if (!name || !c.hal->release_input(name)) { d.reply_err(id, Err::E_PATH, "args.name"); return true; }
    d.reply_ok_raw(id, "true");
    return true;
  }
  if (!strcmp(path, "param")) {
    int vn = doc.get(args, "value");
    if (doc.boolean(vn, b)) v = b; else doc.num(vn, v);
    if (!name || !c.hal->set_param(name, v)) { d.reply_err(id, Err::E_PATH, "unknown param"); return true; }
    d.reply_ok_raw(id, "true");
    return true;
  }
  if (!strcmp(path, "state")) {
    d.reply_ok_raw(id, c.hal->state_json().c_str());
    return true;
  }
  d.reply_err(id, Err::E_PATH, "sim: advance | input | release | param | state");
  return true;
}

uint64_t mono_ms() {
  timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return static_cast<uint64_t>(ts.tv_sec) * 1000u + ts.tv_nsec / 1000000u;
}

}  // namespace

int main(int argc, char** argv) {
  bool realtime = argc > 1 && strcmp(argv[1], "--realtime") == 0;
  static SimHal hal;
  static Device dev(hal);
  Ctx ctx{&hal, &dev};
  dev.set_extension(sim_op, &ctx);
  hal.step_ms();
  dev.tick();
  flush(hal);
  std::string buf;
  char chunk[4096];
  uint64_t t_last = mono_ms();
  for (;;) {
    pollfd p{0, POLLIN, 0};
    int r = poll(&p, 1, realtime ? 1 : -1);
    if (r > 0) {
      ssize_t n = read(0, chunk, sizeof chunk);
      if (n <= 0) break;  // host closed: exit
      buf.append(chunk, static_cast<size_t>(n));
      size_t nl;
      while ((nl = buf.find('\n')) != std::string::npos) {
        std::string line = buf.substr(0, nl);
        buf.erase(0, nl + 1);
        dev.feed_line(line.data(), static_cast<int>(line.size()));
        flush(hal);
      }
    }
    if (realtime) {
      uint64_t t = mono_ms();
      run_ms(ctx, static_cast<long>(t - t_last));
      t_last = t;
    }
  }
  return 0;
}
