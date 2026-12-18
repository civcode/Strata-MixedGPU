Your task is to create an ftxui c++ application that visualizes system information like this:

   SYSTEM + GPU OVERVIEW  •  2026-11-19T21:49:13+01:00  •  4 GPU devices  •  NV 580.178.04 / ROCm 10.1.0
   -----------------------------------------------------------------------------------------------------
   SYSTEM (from top)
   CPU non-idle:                    0.1%  [........................]
   RAM used:      13.4 / 60.5 GiB  22.1%  [=====...................]

   GPU MEMORY
   Dedicated VRAM allocated: 59.4 / 79.7 GiB  [===============.....]  75%
   (Combined allocations, not a single addressable memory pool)

   GPU   MODEL                        GPU%   TEMP       POWER   FAN  VRAM USED / TOTAL       VRAM%  MEMORY
   ----------------------------------------------------------------------------------------------------------------------
   NV0   NVIDIA GeForce RTX 4070 ...    0%   42°C     10/285W    0%  14.6 / 16.0 GiB           91%  [===========.]
   AMD0  Radeon AI PRO R9700            3%   37°C     14/300W   25%  20.5 / 31.9 GiB           64%  [========....]
   AMD1  Radeon AI PRO R9700            3%   36°C     15/300W   25%  24.3 / 31.9 GiB           76%  [=========...]
   AMD2  AMD Radeon Graphics             —      —           —     —  0.0 / 30.2 GiB             0%  shared

   GPU PROCESSES (VRAM reported per GPU)
   ----------------------------------------------------------------------------------------------------------------------
   4659    /usr/lib/xorg/Xorg
            +- NV0      0.00 GiB
   462625  strata-vision-
            +- AMD0     1.30 GiB
   462645  strata
            +- AMD0    18.50 GiB
            +- AMD1    23.50 GiB
   462651  ...eneous/build-0092-cuda/strata
            +- NV0     14.55 GiB

   * AMD Radeon Graphics uses a shared-memory pool; excluded from dedicated VRAM totals.

   Use the file architecture.md for reference.

   When Phase A works and builds, continue with the delivery plan in §13: Phase B (§12, native backends), then the tests and the acceptance checklist (§11, §14). Do not stop to summarize; continue with the next step until you are stopped.



   Project guidelines:
   cmake + ninja
   build with 16 threads
   integrate https://github.com/ArthurSonzogni/FTXUI  with cmake fetch content mechanism
   do not install python packages outside of a virtual environment.. use venv instead
   do not install apt packages
   do not modify any files outside of the pwd which pi agent was started from
   use https://github.com/jarro2783/cxxopts for command line parameters if required. integrate cxxopts use the cmake fetch content mechanism


   my-project/
   +-- bin/
   ¦   +-- my-app
   ¦   +-- my-app-test
   +-- build/
   ¦   +-- main.o
   ¦   +-- application.o
   ¦   +-- utils.o
   +-- docs/
   ¦   +-- README.md
   ¦   +-- architecture.md
   +-- example/
   ¦   +-- basic_usage.cpp
   ¦   +-- advanced_usage.cpp
   +-- include/
   ¦   +-- my-project/
   ¦       +-- application.hpp
   ¦       +-- utils.hpp
   ¦       +-- config.hpp
   +-- lib/
   ¦   +-- libmylibrary.a
   +-- spike/
   ¦   +-- threading_test.cpp
   ¦   +-- memory_test.cpp
   +-- src/
   ¦   +-- main.cpp
   ¦   +-- application.cpp
   ¦   +-- utils.cpp
   +-- test/
   ¦   +-- test_main.cpp
   ¦   +-- test_application.cpp
   ¦   +-- test_utils.cpp
   +-- CMakeLists.txt
   +-- .gitignore
   +-- LICENSE
   +-- README.md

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
   