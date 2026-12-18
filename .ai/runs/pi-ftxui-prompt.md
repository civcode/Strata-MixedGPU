Your task is to create an ftxui c++ application that visualizes all status, metrics, statistics and state information that can be read from the strata http server.

Project guidelines:
cmake + ninja
build with 28 threads
integrate https://github.com/ArthurSonzogni/FTXUI  with cmake fetch content mechanism
use the http documentation in docs/strata-http
do not install python packages outside of a virtual environment.. use venv instead
do not install apt packages
use https://github.com/jarro2783/cxxopts for command line parameters if required. integrate cxxopts use the cmake fetch content mechanism 


my-project/
├── bin/
│   ├── my-app
│   └── my-app-test
├── build/
│   ├── main.o
│   ├── application.o
│   └── utils.o
├── docs/
│   ├── README.md
│   └── architecture.md
├── example/
│   ├── basic_usage.cpp
│   └── advanced_usage.cpp
├── include/
│   └── my-project/
│       ├── application.hpp
│       ├── utils.hpp
│       └── config.hpp
├── lib/
│   └── libmylibrary.a
├── spike/
│   ├── threading_test.cpp
│   └── memory_test.cpp
├── src/
│   ├── main.cpp
│   ├── application.cpp
│   └── utils.cpp
├── test/
│   ├── test_main.cpp
│   ├── test_application.cpp
│   └── test_utils.cpp
├── CMakeLists.txt
├── .gitignore
├── LICENSE
└── README.md

Notes:
bin/ — Compiled executables
build/ — Temporary build files and object files
doc/ — Project documentation
example/ — Example programs demonstrating usage
include/my-project/ — Public project headers
lib/ — Static or shared libraries
spike/ — Experimental code and prototypes
src/ — Application implementation
test/ — Unit and integration tests
CMakeLists.txt — CMake build configuration
