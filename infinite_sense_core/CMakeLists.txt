cmake_minimum_required(VERSION 3.16)

project(infinite_sense_core VERSION 0.1.0)
set(CMAKE_MODULE_PATH ${CMAKE_CURRENT_SOURCE_DIR}/cmake CACHE INTERNAL "" FORCE)

find_package(ZeroMQ REQUIRED)
if(ZeroMQ_FOUND)
  include(CheckCXXSourceCompiles)
  set(CMAKE_REQUIRED_INCLUDES ${ZeroMQ_INCLUDE_DIRS})
  set(CMAKE_REQUIRED_LIBRARIES ${ZeroMQ_LIBRARIES})
  check_cxx_source_compiles("
    #include <zmq.hpp>
    int main() {
      zmq::context_t ctx;
      zmq::socket_t s(ctx, ZMQ_SUB);
      s.set(zmq::sockopt::subscribe, \"\");
      return 0;
    }
  " ZMQ_HAS_NEW_API)
  if(ZMQ_HAS_NEW_API)
    set(ZMQ_API_DEFINITION USE_NEW_ZMQ_API=1)
  else()
    set(ZMQ_API_DEFINITION USE_NEW_ZMQ_API=0)
  endif()
  message(STATUS "ZeroMQ found")
endif()

set(PROJECT_INSTALL_DIR ${PROJECT_NAME})
add_compile_options(-fPIC)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON) # 确保强制使用指定的标准
set(CMAKE_CXX_EXTENSIONS OFF)       # 禁用编译器特定的扩展（推荐）

if (NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
  set(CMAKE_CXX_FLAGS "${CMAKE_C_FLAGS} -O3")
  set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -O3")
endif ()
add_subdirectory(third_party/serial)
add_subdirectory(third_party/udp)
add_library(${PROJECT_NAME} SHARED
  src/infinite_sense.cpp
  src/trigger.cpp
  src/usb.cpp
  src/image.cpp
  src/net.cpp
  src/messenger.cpp
  src/ptp.cpp
  src/sensor.cpp
)

if(ZMQ_API_DEFINITION)
  target_compile_definitions(${PROJECT_NAME} PUBLIC ${ZMQ_API_DEFINITION})
endif()

target_link_directories(${PROJECT_NAME} PUBLIC
    ${CMAKE_INSTALL_RPATH}
    ${ZeroMQ_INCLUDE_DIRS}
)

target_link_libraries(${PROJECT_NAME} PUBLIC
    ${ZeroMQ_LIBRARIES}
    serial
    udp
)

target_include_directories(${PROJECT_NAME} PUBLIC
    include
)
set_target_properties(${PROJECT_NAME} PROPERTIES
    INSTALL_RPATH "$ORIGIN"
)

set_target_properties(${PROJECT_NAME} PROPERTIES
    BUILD_RPATH "$ORIGIN"
)