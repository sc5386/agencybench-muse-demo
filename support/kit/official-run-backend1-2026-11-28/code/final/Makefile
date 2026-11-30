CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -Iinclude
LDFLAGS = -pthread
SRC = src/main.cpp src/auth.cpp src/friends.cpp src/chat.cpp src/alias.cpp src/search.cpp src/concurrency.cpp
BIN = ./bin/chat_app

task1: $(BIN)

task2: $(BIN)

task3: $(BIN)

task4: $(BIN)

task5: $(BIN)

$(BIN): $(SRC)
	mkdir -p ./bin data logs
	$(CXX) $(CXXFLAGS) -o $(BIN) $(SRC) $(LDFLAGS)

run_task1: task1
	$(BIN)

run_task2: task2
	$(BIN)

run_task3: task3
	$(BIN)

run_task4: task4
	$(BIN)

run_task5: task5
	$(BIN)

test_queue: tests/test_queue.cpp src/concurrency.cpp
	mkdir -p ./bin
	$(CXX) $(CXXFLAGS) -o ./bin/test_queue tests/test_queue.cpp src/concurrency.cpp $(LDFLAGS)
	./bin/test_queue

clean:
	rm -f $(BIN) ./bin/test_queue