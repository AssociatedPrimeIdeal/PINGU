from PySide6 import QtCore, QtWidgets

from pingu.runtime.tasks import TaskCancelled
from pingu.ui.editing.segmentation import SegmentationDeviceSelector
from pingu.ui.theme import SemanticButtonBox


def _prepare(device, engine, check_only, progress, log):
    from pingu.algorithms.segmentation.joint_model import precompile_joint_model

    reports = []

    def update(event):
        progress(event)
        if event.get("stage") == "joint_engine_check":
            reports.append(event)
            log(f"{event['message']} · {event['path']}")

    precompile_joint_model(device=device, engine=engine, progress=update, check_only=check_only)
    return reports


class EngineSetupDialog(QtWidgets.QDialog):
    def __init__(self, window, *, devices=None):
        super().__init__(window)
        self.setWindowTitle("Prepare TensorRT Engine")
        self.setMinimumWidth(475)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 16)
        layout.setSpacing(14)
        params = window.workspace.segmentation
        form = QtWidgets.QFormLayout()
        self.device = SegmentationDeviceSelector(self, devices=devices)
        self.device.removeItem(self.device.findData("cpu"))
        self.device.setValue("auto" if params.auto_device == "cpu" else params.auto_device)
        self.precision = QtWidgets.QComboBox()
        self.precision.addItem("FP16", "tensorrt-fp16")
        self.precision.addItem("FP32", "tensorrt-fp32")
        self.precision.setCurrentIndex(max(0, self.precision.findData(params.joint_inference_engine)))
        form.addRow("GPU", self.device)
        form.addRow("Precision", self.precision)
        layout.addLayout(form)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(QtCore.Qt.PlainText)
        self.status.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        layout.addWidget(self.status)
        self.details = QtWidgets.QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMaximumHeight(128)
        layout.addWidget(self.details)
        buttons = SemanticButtonBox(QtWidgets.QDialogButtonBox.Close)
        self.check = buttons.addButton("Check cache", QtWidgets.QDialogButtonBox.ActionRole)
        self.prepare = buttons.addButton("Prepare", QtWidgets.QDialogButtonBox.ApplyRole)
        self.prepare.setDefault(True)
        layout.addWidget(buttons)
        buttons.rejected.connect(self.reject)
        self.check.clicked.connect(lambda: self._run(True))
        self.prepare.clicked.connect(lambda: self._run(False))
        self.device.selectionChanged.connect(self._reset)
        self.precision.currentIndexChanged.connect(self._reset)
        self._reset()

    def _reset(self):
        self.status.setText("Check an existing engine or prepare it before opening a case. "
                            "This does not change Segment & BGC settings.")
        self.details.clear()
        self.details.hide()
        self.adjustSize()

    def _run(self, check_only):
        device, engine = self.device.value(), self.precision.currentData()
        title = "Check TensorRT Cache" if check_only else "Prepare TensorRT Engine"
        self.details.clear()
        self.details.hide()
        try:
            events = self.parent()._run_modal_task(
                title, f"Checking {self.precision.currentText()} · {device}…",
                lambda progress, log: _prepare(device, engine, check_only, progress, log),
            )
            if not events:
                raise RuntimeError("No GPU reported an engine status.")
        except TaskCancelled:
            self.status.setText("Cancelled. Check the cache before retrying.")
            return
        except Exception as exc:
            self.status.setText(str(exc).strip().splitlines()[-1] or "TensorRT preparation failed.")
            self.parent().log(str(exc))
            return
        captions = {"cached": "Verified", "built": "Built and verified",
                    "missing": "Missing · choose Prepare", "invalid": "Incompatible · choose Prepare"}
        self.status.setText("\n".join(
            f"{event['device']} · {event['gpu']} · {captions[event['status']]}" for event in events))
        self.details.setPlainText("\n".join(dict.fromkeys(event["path"] for event in events)))
        self.details.show()
        self.adjustSize()
