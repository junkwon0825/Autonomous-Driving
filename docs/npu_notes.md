# NPU 배포 검토 메모 (Phase 5)

> 이 문서는 **어떤 NPU에서도 실행해 보지 않았다.** [코드] = 이 저장소 코드로 확인, [출처] = 링크한 공식 문서를 열어 확인, [추정] = 판단(검증 필요), [미확인] = 못 찾음.
> 측정값(지연시간·ONNX 일치)은 `results/deploy.md`에만 둔다.

## 1. 우리 모델이 쓰는 연산

| 모델 | 업샘플 | 주요 연산 | 근거 |
|---|---|---|---|
| scratch U-Net (B0·L1) | `ConvTranspose2d` (kernel 2, stride 2) | Conv, BatchNorm, ReLU, MaxPool, ConvTranspose, Concat. 크기가 어긋나면 bilinear 보간 | [코드] `src/lane_segmentation/model.py` |
| smp U-Net (E1: ResNet34, M1: MobileNetV2) | smp 디코더의 nearest `Resize` 5개 (asymmetric, floor) | 위에 더해 입력 정규화(Sub·Div), 패딩 코드에서 생긴 Mod·Shape·Slice·Concat(Pad 노드는 없음), 잔차 Add 또는 depthwise Conv | [코드] `src/lane_segmentation/experiment.py` `Net`. [측정] 내보낸 ONNX 그래프에서 확인 |

[측정] 내보낸 ONNX(opset 17) 노드 수: B0 = Conv 19, Relu 18, MaxPool 4, ConvTranspose 4, Concat 4. E1 = Conv 47, Relu 43, Add 18, Resize 5 외 Shape·Slice·Cast 등. M1 = Conv 63, Clip 35(ReLU6), Resize 5 외. 세 그래프 모두 BatchNormalization 노드가 없다(내보낼 때 Conv에 접힘). smp 그래프의 Mod·Shape·Slice는 `Net`의 동적 패딩 코드에서 나온 것으로 보이며 [추정], 고정 크기로 내보내면 없앨 수 있다.

## 2. 업샘플: ConvTranspose 대 Resize

- [출처] ONNX `Resize`는 `mode`(nearest/linear/cubic)와 `coordinate_transformation_mode`(half_pixel, align_corners, asymmetric, pytorch_half_pixel 등)를 속성으로 가진다. https://onnx.ai/onnx/operators/onnx__Resize.html (페이지 요약으로 확인, 원문 그대로의 인용은 아님)
- [추정] 같은 보간 이름이라도 좌표 변환 방식이 런타임마다 다르게 지원될 수 있다. 변환 뒤에는 PyTorch 출력과 수치 대조가 필요하다.
- [추정] `ConvTranspose`는 학습 파라미터가 있어 양자화 대상이고, `Resize`는 파라미터가 없다. 어느 쪽이 빠른지는 NPU마다 다르며 **측정 전에는 말할 수 없다.**
- [출처] Android NNAPI 연산 표에는 `RESIZE_BILINEAR`와 `TRANSPOSE_CONV_2D`가 모두 있다. 다만 같은 페이지가 NNAPI는 Android 15에서 deprecated라고 경고한다. https://developer.android.com/ndk/guides/neuralnetworks

## 3. BatchNorm 병합과 활성화 병합

- [출처] ONNX Runtime은 "Conv BatchNorm Fusion"을 Basic 수준 그래프 최적화에 두며 모든 실행 공급자에 적용한다고 적고 있다. "Conv Activation Fusion"은 Extended 수준이고 표의 실행 공급자는 CPU다. https://onnxruntime.ai/docs/performance/model-optimizations/graph-optimizations.html
- [추정] NPU 컴파일러도 보통 Conv+BN+ReLU를 한 연산으로 묶지만, 대상 컴파일러의 로그로 확인해야 한다.

## 4. 입력 전처리와 후처리

- [코드] smp 모델은 정규화와 32배수 패딩이 모델 안에 있어 ONNX 그래프에 포함된다. NPU가 `Slice`·`Shape` 같은 연산을 지원하지 않으면 호스트 전처리로 빼야 한다 [추정].
- [코드] TuSimple 후처리(차선 점 추출)는 CPU에서 도는 NumPy/SciPy 코드라 NPU 대상이 아니다. 전체 지연시간은 모델 추론만으로 정해지지 않는다.

## 5. 양자화

- [미확인] 이 저장소에서는 INT8 양자화를 하지 않았다. 정확도 변화는 알 수 없다.
- [추정] 차선처럼 얇고 전경 비율이 낮은 대상은 양자화 뒤 Dice를 따로 재야 한다.

## 6. 확인하지 못한 것

- Coral Edge TPU, TI TIDL, Rockchip, Hailo, Qualcomm, NXP의 연산 지원표: 페이지를 읽지 못했다(리다이렉트·404 또는 확인된 URL 없음). 대상 보드가 정해지면 그 벤더의 지원표를 먼저 확인해야 한다.
