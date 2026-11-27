---
stem: Hands-On LLM Serving and Optimization (2026)
by: claude
model: non-claude
date: 2026-11-14 00:21
---

# Hands-On LLM Serving and Optimization (2026)

## Lĩnh vực
- Large Language Models/LLMOps & Serving
- Machine Learning & Deep Learning/MLOps

## Cấp độ
Trung cấp

## Tag
vLLM, TensorRT-LLM, SGLang, llama.cpp, KV cache, Speculative decoding, Model compression, Qwen3

## Sách nói về
Đây là sách thực hành về triển khai (serving) và tối ưu suy luận LLM. Phần đầu giới thiệu vòng đời mô hình và các kiểu model serving, từ chạy trên thiết bị đến dịch vụ đơn và đa mô hình. Tiếp theo, sách giải thích cách decoder-only Transformer sinh token, cùng hai cách phục vụ là streaming và batch serving. Sau đó sách hướng dẫn tự xây dịch vụ serving đơn và đa mô hình, bàn chuyện tự xây hay mua (build or buy) và cách đo hiệu năng.

Nửa sau phân tích các nút thắt trên GPU khi nạp và chạy mô hình. Sau đó sách đi qua các kỹ thuật tối ưu: batching và scheduling, tối ưu attention/kernel, nén mô hình, prefix caching, speculative decoding, suy luận đa GPU, tách prefill-decode và KV cache nâng cao. Sách so sánh vLLM, TensorRT-LLM, SGLang và llama.cpp, có ví dụ tối ưu Qwen3-14B bằng vLLM. Phần cuối nói về semantic caching, profiling, multimodal, edge AI và multi-LoRA.

## Đọc xong, bạn sẽ học được
- Hiểu từng bước LLM sinh token và vì sao bộ nhớ và băng thông của GPU là nút thắt chính khi serving.
- Biết cách tự xây dịch vụ serving LLM trực tuyến, đơn và đa mô hình, có streaming và batch, và đo được các chỉ số như độ trễ và throughput.
- Biết dùng các kỹ thuật tối ưu như request batching, prefix caching, nén mô hình, speculative decoding, tách prefill-decode và suy luận đa GPU/đa node.
- Biết so sánh và chọn giữa vLLM, TensorRT-LLM, SGLang và llama.cpp cho từng cách triển khai.
- Biết lập kế hoạch tối ưu serving cho một mô hình cụ thể (Qwen3-14B trên vLLM) và cân nhắc các đánh đổi khi tối ưu.
- Nên biết trước: Python, kiến thức cơ bản về deep learning và Transformer, có kinh nghiệm chạy mô hình trên GPU.
