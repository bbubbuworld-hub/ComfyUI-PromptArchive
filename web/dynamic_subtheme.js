import { app } from "/scripts/app.js";

const TARGET_NODE = "bbubbuPromptArchiveArtworkGenerator";
const NONE_OPTION = "선택 안 함";

function findWidget(node, name) {
    return node.widgets ? node.widgets.find((w) => w.name === name) : undefined;
}

async function fetchSubThemes(themeValue, signal) {
    const url = `/promptarchive/sub_themes?theme=${encodeURIComponent(themeValue ?? "")}`;
    const res = await fetch(url, { signal });
    if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
    }
    const data = await res.json();
    if (!Array.isArray(data.sub_themes) || data.sub_themes.length === 0) {
        throw new Error("응답에 sub_themes 배열이 없음");
    }
    return data.sub_themes;
}

function applySubThemeOptions(node, subThemeWidget, options) {
    subThemeWidget.options = subThemeWidget.options || {};
    subThemeWidget.options.values = [...options];

    if (!options.includes(subThemeWidget.value)) {
        subThemeWidget.value = options.includes(NONE_OPTION) ? NONE_OPTION : options[0];
    }

    if (node.graph) {
        node.graph.setDirtyCanvas(true, true);
    }
}

async function updateSubThemeForNode(node) {
    const themeWidget = findWidget(node, "theme");
    const subThemeWidget = findWidget(node, "sub_theme");
    if (!themeWidget || !subThemeWidget) {
        return;
    }

    if (node._subThemeAbortController) {
        node._subThemeAbortController.abort();
    }
    const controller = new AbortController();
    node._subThemeAbortController = controller;

    try {
        const options = await fetchSubThemes(themeWidget.value, controller.signal);

        // 응답이 온 시점에 이미 더 최신 요청으로 교체됐다면 이 결과는 버린다.
        if (node._subThemeAbortController !== controller) {
            return;
        }

        applySubThemeOptions(node, subThemeWidget, options);
    } catch (err) {
        if (err && err.name === "AbortError") {
            return;
        }
        console.warn("[PromptArchive] sub_theme 목록 갱신 실패, 기존 목록 유지:", err);
    }
}

function wrapThemeCallback(node, themeWidget) {
    if (themeWidget._promptArchiveWrapped) {
        return;
    }

    const originalCallback = themeWidget.callback;
    themeWidget.callback = function (...callbackArgs) {
        const callbackResult = originalCallback
            ? originalCallback.apply(this, callbackArgs)
            : undefined;
        updateSubThemeForNode(node);
        return callbackResult;
    };
    themeWidget._promptArchiveWrapped = true;
}

app.registerExtension({
    name: "PromptArchive.DynamicSubTheme",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== TARGET_NODE) {
            return;
        }

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            const result = onNodeCreated ? onNodeCreated.apply(this, arguments) : undefined;
            const node = this;

            const themeWidget = findWidget(node, "theme");
            if (themeWidget) {
                wrapThemeCallback(node, themeWidget);
            }

            requestAnimationFrame(() => updateSubThemeForNode(node));
            return result;
        };

        const onConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            const result = onConfigure ? onConfigure.apply(this, arguments) : undefined;
            const node = this;

            requestAnimationFrame(() => updateSubThemeForNode(node));
            return result;
        };
    },
});
