// Unit test for ThreadSafeQueue: FIFO order + thread-safety.
#include "concurrency.hpp"

#include <atomic>
#include <cassert>
#include <iostream>
#include <thread>
#include <vector>

static void test_fifo_order() {
    ThreadSafeQueue q;
    q.push({"alice", "m1"});
    q.push({"Bob", "m2"});
    q.push({"alice", "m3"});
    AutoMsg m;
    assert(q.size() == 3);
    assert(q.try_pop(m) && m.friend_name == "alice" && m.text == "m1");
    assert(q.try_pop(m) && m.friend_name == "Bob" && m.text == "m2");
    assert(q.try_pop(m) && m.friend_name == "alice" && m.text == "m3");
    assert(q.empty());
    assert(!q.try_pop(m));
    std::cout << "FIFO order: PASS" << std::endl;
}

static void test_thread_safety() {
    ThreadSafeQueue q;
    const int kProducers = 4;
    const int kPerProducer = 250;
    std::atomic<int> produced{0};
    std::vector<std::thread> ts;
    for (int p = 0; p < kProducers; ++p) {
        ts.emplace_back([&, p] {
            for (int i = 0; i < kPerProducer; ++i) {
                q.push({"f" + std::to_string(p), "msg" + std::to_string(i)});
                ++produced;
            }
        });
    }
    for (auto& t : ts) t.join();
    assert((int)q.size() == kProducers * kPerProducer);
    int consumed = 0;
    AutoMsg m;
    while (q.try_pop(m)) ++consumed;
    assert(consumed == kProducers * kPerProducer);
    assert(q.empty());
    std::cout << "Thread-safety (" << consumed << " msgs): PASS" << std::endl;
}

static void test_wait_pop_timeout() {
    ThreadSafeQueue q;
    AutoMsg m;
    auto t0 = std::chrono::steady_clock::now();
    assert(!q.wait_pop(m, 100));
    auto dt = std::chrono::steady_clock::now() - t0;
    assert(dt >= std::chrono::milliseconds(80));
    q.push({"alice", "hello"});
    assert(q.wait_pop(m, 1000) && m.text == "hello");
    std::cout << "wait_pop timeout: PASS" << std::endl;
}

int main() {
    test_fifo_order();
    test_thread_safety();
    test_wait_pop_timeout();
    std::cout << "ALL QUEUE TESTS PASSED" << std::endl;
    return 0;
}
