#include "concurrency.hpp"

#include <chrono>
#include <random>

void ThreadSafeQueue::push(AutoMsg msg) {
    {
        std::lock_guard<std::mutex> lk(m_);
        if (shutdown_) return;
        q_.push(std::move(msg));
    }
    cv_.notify_one();
}

bool ThreadSafeQueue::try_pop(AutoMsg& out) {
    std::lock_guard<std::mutex> lk(m_);
    if (q_.empty()) return false;
    out = std::move(q_.front());
    q_.pop();
    return true;
}

bool ThreadSafeQueue::wait_pop(AutoMsg& out, int timeout_ms) {
    std::unique_lock<std::mutex> lk(m_);
    if (!cv_.wait_for(lk, std::chrono::milliseconds(timeout_ms),
                      [&] { return !q_.empty() || shutdown_; })) {
        return false;
    }
    if (q_.empty()) return false;
    out = std::move(q_.front());
    q_.pop();
    return true;
}

size_t ThreadSafeQueue::size() {
    std::lock_guard<std::mutex> lk(m_);
    return q_.size();
}

bool ThreadSafeQueue::empty() {
    std::lock_guard<std::mutex> lk(m_);
    return q_.empty();
}

void ThreadSafeQueue::shutdown() {
    {
        std::lock_guard<std::mutex> lk(m_);
        shutdown_ = true;
    }
    cv_.notify_all();
}

bool ThreadSafeQueue::is_shutdown() {
    std::lock_guard<std::mutex> lk(m_);
    return shutdown_;
}

static std::string pick_msg(std::mt19937& rng, const std::string& fr) {
    static const char* kMsgs[] = {
        "hey, are you there?",
        "ping! just checking in",
        "did you see my last message?",
        "lol that reminds me of something",
        "brb, grabbing coffee",
        "what's up?",
        "yo! long time no chat",
        "quick question for you",
    };
    std::uniform_int_distribution<size_t> d(0, sizeof(kMsgs) / sizeof(kMsgs[0]) - 1);
    (void)fr;
    return kMsgs[d(rng)];
}

void start_background_producers(ThreadSafeQueue& q,
                                const std::vector<std::string>& friends,
                                std::vector<std::thread>& threads,
                                std::atomic<bool>& running,
                                int min_ms, int max_ms) {
    running.store(true);
    for (const std::string& fr : friends) {
        threads.emplace_back([&, fr] {
            std::random_device rd;
            std::mt19937 rng(rd() ^ std::hash<std::string>{}(fr) ^
                             (unsigned)std::chrono::steady_clock::now().time_since_epoch().count());
            std::uniform_int_distribution<int> dist(min_ms, max_ms);
            // Stagger first message so N friends don't fire simultaneously.
            {
                std::uniform_int_distribution<int> first(400, 1500);
                int fms = first(rng);
                auto end = std::chrono::steady_clock::now() + std::chrono::milliseconds(fms);
                while (running.load() && std::chrono::steady_clock::now() < end) {
                    std::this_thread::sleep_for(std::chrono::milliseconds(50));
                }
            }
            while (running.load()) {
                AutoMsg m{fr, pick_msg(rng, fr)};
                q.push(std::move(m));
                int wait = dist(rng);
                auto end = std::chrono::steady_clock::now() + std::chrono::milliseconds(wait);
                while (running.load() && std::chrono::steady_clock::now() < end) {
                    std::this_thread::sleep_for(std::chrono::milliseconds(50));
                }
            }
        });
    }
}

void stop_background_producers(std::vector<std::thread>& threads,
                               std::atomic<bool>& running,
                               ThreadSafeQueue& q) {
    running.store(false);
    q.shutdown();
    for (auto& t : threads) {
        if (t.joinable()) t.join();
    }
    threads.clear();
}

int run_concurrency_selftest() {
    ThreadSafeQueue q;
    std::vector<std::thread> threads;
    std::atomic<bool> running{false};
    start_background_producers(q, {"alice", "Bob"}, threads, running, 300, 700);
    int processed = 0;
    auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(5);
    while (std::chrono::steady_clock::now() < deadline) {
        AutoMsg m;
        if (q.wait_pop(m, 200)) {
            ++processed;
        }
    }
    stop_background_producers(threads, running, q);
    // Drain any leftovers so count reflects everything produced.
    AutoMsg m;
    while (q.try_pop(m)) ++processed;
    return processed;
}
