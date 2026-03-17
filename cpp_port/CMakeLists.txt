cmake_minimum_required(VERSION 3.25)

project(DeltaNative LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(DELTA_ENABLE_OPENCV "Enable OpenCV-backed capture and image processing." OFF)
option(DELTA_ENABLE_ONNXRUNTIME "Enable ONNX Runtime-backed inference." OFF)
option(DELTA_ENABLE_HTTP_FRONTEND "Enable the runtime HTTP tuning frontend." OFF)
option(DELTA_ENABLE_CUDA_D3D11_INTEROP "Build the native D3D11/CUDA capture probe." OFF)
option(DELTA_ENABLE_CUDA_PIPELINE "Enable CUDA-backed capture + preprocess support in delta_native." OFF)

add_executable(delta_native
    src/app.cpp
    src/capture.cpp
    src/control.cpp
    src/frontend.cpp
    src/inference.cpp
    src/main.cpp
    src/tracking.cpp
)

target_include_directories(delta_native
    PRIVATE
        ${CMAKE_CURRENT_SOURCE_DIR}/include
        ${CMAKE_CURRENT_SOURCE_DIR}/third_party/onnxruntime/include
)

if(WIN32)
    target_compile_definitions(delta_native PRIVATE NOMINMAX WIN32_LEAN_AND_MEAN)
    target_link_libraries(delta_native PRIVATE d3d11 dxgi user32 ws2_32)
endif()

if(DELTA_ENABLE_CUDA_PIPELINE OR DELTA_ENABLE_CUDA_D3D11_INTEROP)
    if(NOT WIN32)
        message(FATAL_ERROR "CUDA support currently requires Windows.")
    endif()

    enable_language(CUDA)
    find_package(CUDAToolkit REQUIRED)
endif()

if(DELTA_ENABLE_CUDA_PIPELINE)
    target_sources(delta_native PRIVATE src/gpu_preprocess.cu)
    target_include_directories(delta_native PRIVATE ${CUDAToolkit_INCLUDE_DIRS})
    target_compile_definitions(delta_native PRIVATE DELTA_WITH_CUDA_PIPELINE=1)
    set_target_properties(delta_native PROPERTIES
        CUDA_STANDARD 17
        CUDA_STANDARD_REQUIRED ON
        CUDA_SEPARABLE_COMPILATION ON
    )
    target_link_libraries(delta_native PRIVATE ${CUDA_CUDART})
endif()

if(DELTA_ENABLE_OPENCV)
    find_package(OpenCV REQUIRED COMPONENTS core imgproc video tracking)
    target_link_libraries(delta_native PRIVATE ${OpenCV_LIBS})
    target_compile_definitions(delta_native PRIVATE DELTA_WITH_OPENCV=1)
endif()

if(DELTA_ENABLE_ONNXRUNTIME)
    message(STATUS "DELTA_ENABLE_ONNXRUNTIME is ON. Add your ONNX Runtime import logic here.")
    target_compile_definitions(delta_native PRIVATE DELTA_WITH_ONNXRUNTIME=1)
endif()

if(DELTA_ENABLE_HTTP_FRONTEND)
    message(STATUS "DELTA_ENABLE_HTTP_FRONTEND is ON. Add your preferred HTTP library here.")
    target_compile_definitions(delta_native PRIVATE DELTA_WITH_HTTP_FRONTEND=1)
endif()

if(DELTA_ENABLE_CUDA_D3D11_INTEROP)
    add_executable(delta_cuda_capture_probe
        src/cuda_capture_probe.cu
    )

    target_include_directories(delta_cuda_capture_probe
        PRIVATE
            ${CMAKE_CURRENT_SOURCE_DIR}/include
            ${CUDAToolkit_INCLUDE_DIRS}
    )

    target_compile_definitions(delta_cuda_capture_probe
        PRIVATE
            NOMINMAX
            WIN32_LEAN_AND_MEAN
    )

    set_target_properties(delta_cuda_capture_probe PROPERTIES
        CUDA_STANDARD 17
        CUDA_STANDARD_REQUIRED ON
        CUDA_SEPARABLE_COMPILATION ON
    )

    target_link_libraries(delta_cuda_capture_probe
        PRIVATE
            d3d11
            dxgi
            ${CUDA_CUDART}
    )
endif()
