#pragma once
#include <atomic>
#include <condition_variable>
#include <mutex>
#include <queue>
#include <string>
#include <thread>
#include <vector>

struct AutoMsg {
    std::string friend_name;
    std::string text;
};

class ThreadSafeQueue {
public:
    ThreadSafeQueue() : shutdown_(false) {}
    ThreadSafeQueue(const ThreadSafeQueue&) = delete;
    ThreadSafeQueue& operator=(const ThreadSafeQueue&) = delete;

    void push(AutoMsg msg);
    // Non-blocking pop. Returns false if empty.
    bool try_pop(AutoMsg& out);
    // Blocking pop with timeout (ms). Returns false on timeout/shutdown-empty.
    bool wait_pop(AutoMsg& out, int timeout_ms);
    size_t size();
    bool empty();
    void shutdown();
    bool is_shutdown();

private:
    std::queue<AutoMsg> q_;
    std::mutex m_;
    std::condition_variable cv_;
    bool shutdown_;
};

// Start one producer thread per friend. Each pushes a message every
// [min_ms, max_ms] (randomized). Returns immediately; threads run until stop.
void start_background_producers(ThreadSafeQueue& q,
                                const std::vector<std::string>& friends,
                                std::vector<std::thread>& threads,
                                std::atomic<bool>& running,
                                int min_ms = 3000, int max_ms = 6000);

void stop_background_producers(std::vector<std::thread>& threads,
                               std::atomic<bool>& running,
                               ThreadSafeQueue& q);

// Runs ~5s without UI: spawns producers, drains queue, returns count.
int run_concurrency_selftest();
