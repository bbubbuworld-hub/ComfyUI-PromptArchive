import { app } from "/scripts/app.js";

const TARGET_NODE = "bbubbuPromptArchiveArtworkGenerator";
const CUSTOM_OPTION = "Custom";

// Auto from Image 모드일 때 비활성화할 Manual 전용 위젯과, 그 반대로 Manual일 때
// 비활성화할 Auto 전용 위젯. .value는 전혀 건드리지 않고 .disabled만 토글하므로
// 워크플로 저장/로드 값에는 영향이 없다 (저장되는 건 .value뿐).
const MANUAL_WIDGET_NAMES = ["aspect_ratio", "resolution_preset", "canvas_width", "canvas_height"];
const AUTO_WIDGET_NAMES = ["auto_resolution"];
const AUTO_MODE_VALUE = "Auto from Image";

function findWidget(node, name) {
    return node.widgets ? node.widgets.find((w) => w.name === name) : undefined;
}

// Resolution Preset 값은 "긴 변" 기준 픽셀값이다. 비율이 1:1이면 두 변 모두 그
// 값을 그대로 쓰고, 그 외에는 짧은 변만 비율로 계산한 뒤 가장 가까운 16의 배수로
// 보정한다 (canvas_width/height 위젯 자체가 step=16이라 실제 downstream 노드
// 제약(GPT-Image-2의 16의 배수 요구 등)과도 맞아떨어진다).
function roundTo16(value) {
    return Math.round(value / 16) * 16;
}

function calculateCanvasSize(aspectRatio, resolutionPreset) {
    if (aspectRatio === CUSTOM_OPTION || resolutionPreset === CUSTOM_OPTION) {
        return null;
    }

    const [ratioWStr, ratioHStr] = String(aspectRatio).split(":");
    const ratioW = Number(ratioWStr);
    const ratioH = Number(ratioHStr);
    const longSide = Number(resolutionPreset);

    if (
        !Number.isFinite(ratioW) || !Number.isFinite(ratioH) || !Number.isFinite(longSide) ||
        ratioW <= 0 || ratioH <= 0 || longSide <= 0
    ) {
        return null;
    }

    if (ratioW === ratioH) {
        return { width: longSide, height: longSide };
    }

    if (ratioW > ratioH) {
        return { width: longSide, height: roundTo16((longSide * ratioH) / ratioW) };
    }

    return { width: roundTo16((longSide * ratioW) / ratioH), height: longSide };
}

function clampToWidgetRange(value, widget) {
    const min = (widget.options && widget.options.min) ?? 256;
    const max = (widget.options && widget.options.max) ?? 8192;
    return Math.min(Math.max(value, min), max);
}

// aspect_ratio/resolution_preset 콜백에서만 호출된다 — canvas_width/canvas_height
// 위젯 자체의 콜백은 절대 건드리지 않으므로, 사용자가 프리셋 적용 후 두 값을
// 수동으로 수정해도 이 함수가 다시 덮어쓰는 일은 없다. onNodeCreated/onConfigure
// 에서는 절대 호출하지 않는다 (워크플로우 로드/복제 시 저장된 값을 그대로 복원
// 하기 위함 — 수동 수정값이 프리셋 재계산으로 덮어써지는 것을 방지).
function updateCanvasSizeForNode(node) {
    const aspectWidget = findWidget(node, "aspect_ratio");
    const presetWidget = findWidget(node, "resolution_preset");
    const widthWidget = findWidget(node, "canvas_width");
    const heightWidget = findWidget(node, "canvas_height");
    if (!aspectWidget || !presetWidget || !widthWidget || !heightWidget) {
        return;
    }

    const size = calculateCanvasSize(aspectWidget.value, presetWidget.value);
    if (!size) {
        return;
    }

    widthWidget.value = clampToWidgetRange(size.width, widthWidget);
    heightWidget.value = clampToWidgetRange(size.height, heightWidget);

    if (node.graph) {
        node.graph.setDirtyCanvas(true, true);
    }
}

function wrapCanvasPresetCallback(widget, node) {
    if (widget._promptArchiveCanvasWrapped) {
        return;
    }

    const originalCallback = widget.callback;
    widget.callback = function (...callbackArgs) {
        const callbackResult = originalCallback
            ? originalCallback.apply(this, callbackArgs)
            : undefined;
        updateCanvasSizeForNode(node);
        return callbackResult;
    };
    widget._promptArchiveCanvasWrapped = true;
}

function wrapCanvasSizeWidgets(node) {
    const aspectWidget = findWidget(node, "aspect_ratio");
    const presetWidget = findWidget(node, "resolution_preset");
    if (aspectWidget) {
        wrapCanvasPresetCallback(aspectWidget, node);
    }
    if (presetWidget) {
        wrapCanvasPresetCallback(presetWidget, node);
    }
}

// resolution_mode 값에 따라 Manual 전용 위젯 <-> Auto 전용 위젯의 .disabled를
// 서로 반대로 맞춘다. .value는 절대 변경하지 않는다 — 어느 방향으로 전환하든
// 각 위젯이 마지막으로 갖고 있던 값은 그대로 보존된다.
function updateResolutionWidgetsEnabled(node) {
    const modeWidget = findWidget(node, "resolution_mode");
    if (!modeWidget) {
        return;
    }

    const isAuto = modeWidget.value === AUTO_MODE_VALUE;
    for (const name of MANUAL_WIDGET_NAMES) {
        const widget = findWidget(node, name);
        if (widget) {
            widget.disabled = isAuto;
        }
    }
    for (const name of AUTO_WIDGET_NAMES) {
        const widget = findWidget(node, name);
        if (widget) {
            widget.disabled = !isAuto;
        }
    }

    if (node.graph) {
        node.graph.setDirtyCanvas(true, true);
    }
}

// resolution_mode 위젯 콜백을 감싸서 변경될 때마다 활성/비활성 상태를 다시 계산한다.
// updateCanvasSizeForNode(값을 덮어씀)와 달리 이 함수는 .disabled만 바꾸므로
// onNodeCreated/onConfigure에서 바로 호출해도 저장된 값을 해치지 않는다.
function wrapResolutionModeCallback(widget, node) {
    if (widget._promptArchiveModeWrapped) {
        return;
    }

    const originalCallback = widget.callback;
    widget.callback = function (...callbackArgs) {
        const callbackResult = originalCallback
            ? originalCallback.apply(this, callbackArgs)
            : undefined;
        updateResolutionWidgetsEnabled(node);
        return callbackResult;
    };
    widget._promptArchiveModeWrapped = true;
}

app.registerExtension({
    name: "PromptArchive.DynamicCanvasSize",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== TARGET_NODE) {
            return;
        }

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const result = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;
            wrapCanvasSizeWidgets(this);
            const modeWidget = findWidget(this, "resolution_mode");
            if (modeWidget) {
                wrapResolutionModeCallback(modeWidget, this);
            }
            // disabled는 저장되는 값이 아니라 매번 resolution_mode의 현재 값에서
            // 다시 계산해야 하는 순수 UI 상태이므로, 값 복원과 달리 바로 호출해도 안전하다.
            updateResolutionWidgetsEnabled(this);
            return result;
        };

        const onConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            const result = onConfigure ? onConfigure.apply(this, arguments) : undefined;
            // 콜백 래핑만 하고 재계산은 실행하지 않는다 — 저장된 aspect_ratio/
            // resolution_preset/canvas_width/canvas_height 값을 그대로 복원한다.
            wrapCanvasSizeWidgets(this);
            const modeWidget = findWidget(this, "resolution_mode");
            if (modeWidget) {
                wrapResolutionModeCallback(modeWidget, this);
            }
            updateResolutionWidgetsEnabled(this);
            return result;
        };
    },
});
