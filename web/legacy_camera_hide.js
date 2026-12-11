import { app } from "/scripts/app.js";

const TARGET_NODE = "bbubbuPromptArchiveArtworkGenerator";
const NONE_OPTION = "선택 안 함";
const CAMERA_WIDGET_NAME = "camera";

function findWidget(node, name) {
    return node.widgets ? node.widgets.find((w) => w.name === name) : undefined;
}

// .type/.computeSize만 바꿔 화면에 그리지 않게 한다. .value와 .serializeValue는
// 절대 건드리지 않으므로 숨김 상태에서도 widgets_values 저장/복원은 평소와 똑같이
// 동작한다 (node.widgets 배열 자체의 순서·길이·구성원도 변경하지 않는다).
function hideWidget(widget) {
    if (widget._promptArchiveLegacyHidden) {
        return;
    }
    widget._promptArchiveOrigType = widget.type;
    widget._promptArchiveOrigComputeSize = widget.computeSize;
    widget.type = "promptarchive_hidden_" + widget._promptArchiveOrigType;
    widget.computeSize = () => [0, -4];
    widget._promptArchiveLegacyHidden = true;
}

function showWidget(widget) {
    if (!widget._promptArchiveLegacyHidden) {
        return;
    }
    widget.type = widget._promptArchiveOrigType;
    widget.computeSize = widget._promptArchiveOrigComputeSize;
    delete widget._promptArchiveOrigType;
    delete widget._promptArchiveOrigComputeSize;
    delete widget._promptArchiveLegacyHidden;
}

// camera 위젯의 현재 .value만 보고 숨김 여부를 정한다 — "선택 안 함"(신규 노드의
// 기본값, 또는 구 체계를 쓰지 않는 workflow)이면 숨기고, 실제 선택값이 있으면
// (과거에 저장된 workflow) 그대로 보여준다. onNodeCreated/onConfigure 양쪽 모두
// 원본 콜백을 먼저 호출한 뒤에만 이 함수를 실행하므로, ComfyUI의 실제 positional
// widgets_values 복원이 끝난 다음에만 개입한다.
function applyCameraVisibility(node) {
    const cameraWidget = findWidget(node, CAMERA_WIDGET_NAME);
    if (!cameraWidget) {
        return;
    }

    if (cameraWidget.value === NONE_OPTION) {
        hideWidget(cameraWidget);
    } else {
        showWidget(cameraWidget);
    }

    if (node.graph) {
        node.graph.setDirtyCanvas(true, true);
    }
}

app.registerExtension({
    name: "PromptArchive.LegacyCameraHide",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== TARGET_NODE) {
            return;
        }

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const result = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;
            applyCameraVisibility(this);
            return result;
        };

        const onConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            const result = onConfigure ? onConfigure.apply(this, arguments) : undefined;
            applyCameraVisibility(this);
            return result;
        };
    },
});
