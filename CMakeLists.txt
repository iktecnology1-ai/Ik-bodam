cmake_minimum_required(VERSION 3.16)
project(BodamCore LANGUAGES CXX)

add_library(bodam_core SHARED cpp/bodam_core.cpp)
target_compile_features(bodam_core PRIVATE cxx_std_17)
set_target_properties(bodam_core PROPERTIES
    OUTPUT_NAME "bodam_core"
    CXX_VISIBILITY_PRESET hidden
    VISIBILITY_INLINES_HIDDEN YES
)
