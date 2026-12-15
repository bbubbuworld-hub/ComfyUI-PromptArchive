import { app } from "/scripts/app.js";

const TARGET_NODE = "bbubbuPromptArchiveArtworkGenerator";
const ANCHOR_WIDGET_NAME = "asset_type";
const MOVED_WIDGET_NAME = "body_type";

// body_type의 "글래머러스 체형 (Glamorous Figure)" 표시 이름을 "볼륨감 있는 체형
// (Curvy Figure)"로 바꾼 뒤(2026-12-15), 구 표시 문자열이 저장된 workflow를 불러오면
// 위젯 값은 네이티브 위치 기반 복원 그대로 구 문자열을 담고 있지만 현재 콤보 옵션
// 목록에는 그 문자열이 없다(목록은 매번 현재 name 필드로 다시 만들어지기 때문). 그
// 결과 드롭다운에는 목록에 없는 값이 그대로 남아 보인다. nodes.py의
// _LEGACY_DISPLAY_ALIASES(실행 시 내부적으로 같은 파일을 찾아줌)와 별개로, 화면에도
// 현재 옵션으로 보이도록 이 표만큼만 값 자체를 새 표시 문자열로 바꿔준다.
const BODY_TYPE_VALUE_ALIASES = new Map([
    ["글래머러스 체형 (Glamorous Figure) [공용]", "볼륨감 있는 체형 (Curvy Figure) [공용]"],
]);

function findWidgetIndex(node, name) {
    return node.widgets ? node.widgets.findIndex((w) => w.name === name) : -1;
}

// body_type 위젯의 .value만 보고, 구 표시 문자열이면 현재 표시 문자열로 바꾼다. 다른
// 값(이미 새 이름, "선택 안 함", 나머지 6종, 혹은 위젯 자체가 없는 구버전 노드)은
// 전혀 건드리지 않는다 — 네이티브 위치 기반 복원이 끝난 뒤에만 불러야 한다(아래
// configure 래퍼 참고). widgets_values 배열 자체나 그 순서는 건드리지 않는다.
function migrateLegacyBodyTypeValue(node) {
    if (!node.widgets) {
        return;
    }
    const idx = findWidgetIndex(node, MOVED_WIDGET_NAME);
    if (idx === -1) {
        return;
    }
    const widget = node.widgets[idx];
    if (!BODY_TYPE_VALUE_ALIASES.has(widget.value)) {
        return;
    }
    widget.value = BODY_TYPE_VALUE_ALIASES.get(widget.value);
}

// Python INPUT_TYPES()가 선언한 원본(직렬화 기준) 순서를 노드 생성 시점에 한 번만 캡처해
// node 인스턴스에 보관한다. 이후 화면 표시 순서를 바꿔도 저장(serialize) 시에는 항상 이
// 순서로 값을 되돌려 쓴다 — 그래야 widgets_values가 Python 선언 순서와 항상 일치해
// 기존/신규 workflow 모두 위치 기반 복원이 깨지지 않는다.
function captureCanonicalOrder(node) {
    if (!node._promptArchiveCanonicalWidgetNames && node.widgets) {
        node._promptArchiveCanonicalWidgetNames = node.widgets.map((w) => w.name);
    }
}

// body_type 위젯 객체를 asset_type 바로 다음으로 옮긴다. node.widgets 배열의 "순서"만
// 바뀌고 각 위젯 객체(.name/.value/.options/.callback 등)는 전혀 건드리지 않는다. 이미
// 올바른 위치면 아무 것도 하지 않는다(멱등) — onNodeCreated(지연 호출)와 configure 양쪽
// 에서 호출돼도 안전하다. asset_type/body_type이 없는 구버전 노드 정의에서는 아무
// 작업도 하지 않는다.
function reorderForDisplay(node) {
    if (!node.widgets) {
        return;
    }
    const anchorIdx = findWidgetIndex(node, ANCHOR_WIDGET_NAME);
    const movedIdx = findWidgetIndex(node, MOVED_WIDGET_NAME);
    if (anchorIdx === -1 || movedIdx === -1 || movedIdx === anchorIdx + 1) {
        return;
    }

    const [movedWidget] = node.widgets.splice(movedIdx, 1);
    const newAnchorIdx = findWidgetIndex(node, ANCHOR_WIDGET_NAME);
    node.widgets.splice(newAnchorIdx + 1, 0, movedWidget);

    if (node.graph) {
        node.graph.setDirtyCanvas(true, true);
    }
}

// node.widgets를 캡처해둔 캐노니컬(Python 선언) 이름 순서로 되돌린다. 값은 전혀
// 건드리지 않고 배열 순서만 되돌린다 — configure()가 "이미 화면용으로 재배열된" 노드에
// 다시 호출되는 경우(undo/redo 등으로 같은 노드 인스턴스가 재사용되는 경우) 네이티브
// 위치 기반 복원이 반드시 캐노니컬 순서를 기준으로 동작하도록 보장하기 위해 쓴다.
// 캐노니컬 목록에 없는 위젯은(이론상 없어야 하지만 방어적으로) 끝에 그대로 둔다.
function restoreCanonicalLiveOrder(node) {
    const canonical = node._promptArchiveCanonicalWidgetNames;
    if (!canonical || !node.widgets) {
        return;
    }
    const byName = new Map(node.widgets.map((w) => [w.name, w]));
    const reordered = canonical.map((name) => byName.get(name)).filter(Boolean);
    if (reordered.length !== node.widgets.length) {
        // 캐노니컬 목록과 실제 위젯 구성이 어긋나면(예상치 못한 상태) 손대지 않는다.
        return;
    }
    node.widgets.length = 0;
    node.widgets.push(...reordered);
}

// onSerialize(저장 직후 호출)에서 쓴다. 이 시점에는 info.widgets_values가 이미 "현재
// 화면 표시 순서" 그대로 채워져 있으므로, 캡처해둔 원본(Python 선언) 순서를 기준으로
// 같은 값을 다시 배열해 되돌려 쓴다. 위젯 구성이 예상과 다르면(길이 불일치, 이름 불일치
// 등) 아무 것도 손대지 않고 그대로 둔다 — 추측으로 잘못된 값을 저장하는 것보다 기존
// 동작(화면 순서 그대로 저장)을 유지하는 쪽이 안전하다.
function restoreCanonicalSerializedOrder(node, info) {
    const canonical = node._promptArchiveCanonicalWidgetNames;
    if (!canonical || !info || !Array.isArray(info.widgets_values) || !node.widgets) {
        return;
    }

    const widgetsByName = new Map(node.widgets.map((w) => [w.name, w]));
    const serializableCanonicalNames = canonical.filter((name) => {
        const w = widgetsByName.get(name);
        return w && w.serialize !== false;
    });
    const serializableCurrent = node.widgets.filter((w) => w.serialize !== false);

    if (
        serializableCanonicalNames.length !== info.widgets_values.length ||
        serializableCurrent.length !== info.widgets_values.length
    ) {
        return;
    }

    const valueByName = new Map();
    serializableCurrent.forEach((w, i) => valueByName.set(w.name, info.widgets_values[i]));

    if (!serializableCanonicalNames.every((name) => valueByName.has(name))) {
        return;
    }

    info.widgets_values = serializableCanonicalNames.map((name) => valueByName.get(name));
}

app.registerExtension({
    name: "PromptArchive.ReorderBodyType",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== TARGET_NODE) {
            return;
        }
        if (nodeType.prototype._promptArchiveReorderBodyTypePatched) {
            return;
        }
        nodeType.prototype._promptArchiveReorderBodyTypePatched = true;

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const result = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;
            const node = this;
            captureCanonicalOrder(node);
            // configure()가 바로 뒤이어 동기적으로 호출되는 경우(workflow 로드/붙여넣기/
            // 복제) 그 위치 기반 복원이 먼저 완전히 끝난 뒤에만 재배열하기 위해 다음
            // 프레임으로 미룬다. configure()가 전혀 호출되지 않는 완전히 새 노드라면 이
            // 호출이 유일한 재배열 지점이 된다 — 두 경로 모두에서 안전하게 동작한다.
            requestAnimationFrame(() => reorderForDisplay(node));
            return result;
        };

        // onConfigure(프로퍼티 콜백)가 아니라 configure() 메서드 자체를 감싼다. 이유:
        // onConfigure 콜백은 litegraph의 네이티브 위치 기반 widgets_values 복원이 이미
        // 끝난 "뒤"에 호출되므로, 그 시점에 재배열해도 "이번" 복원 자체는 돕지 못한다.
        // 특히 undo/redo 등으로 이미 화면용으로 재배열된 같은 노드 인스턴스에 configure()가
        // 다시 호출되는 경우, 네이티브 복원이 "재배열된 순서"를 기준으로 동작해버려 값이
        // 어긋난다(Node.js 재현 테스트로 실제 확인됨). 그래서 네이티브 configure()를 호출하기
        // "전"에 캐노니컬 순서로 되돌려두고, 복원이 끝난 뒤에만 화면용으로 다시 재배열한다.
        const configure = nodeType.prototype.configure;
        nodeType.prototype.configure = function (info) {
            captureCanonicalOrder(this);
            restoreCanonicalLiveOrder(this);
            const result = configure ? configure.apply(this, arguments) : undefined;
            migrateLegacyBodyTypeValue(this);
            reorderForDisplay(this);
            return result;
        };

        const onSerialize = nodeType.prototype.onSerialize;
        nodeType.prototype.onSerialize = function (info) {
            const result = onSerialize ? onSerialize.apply(this, arguments) : undefined;
            restoreCanonicalSerializedOrder(this, info);
            return result;
        };
    },
});
