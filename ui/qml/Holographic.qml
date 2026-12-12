import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: holo
    visible: false
    width: 1440
    height: 900
    minimumWidth: 1040
    minimumHeight: 680
    color: "#030811"
    title: "J.A.R.V.I.S. — HOLOGRAPHIC INTERFACE"
    flags: Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint |
           Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint

    property color cyan: "#75E9FF"
    property color teal: "#60F4D3"
    property color dim: "#66899B"
    property string clockValue: Qt.formatDateTime(new Date(), "hh:mm:ss")

    onClosing: function(close) {
        close.accepted = false
        holo.hide()
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: holo.clockValue = Qt.formatDateTime(new Date(), "hh:mm:ss")
    }

    background: Rectangle {
        color: "#030811"
        Rectangle {
            width: parent.width * 0.62
            height: width
            radius: width / 2
            anchors.centerIn: parent
            color: "#07304A"
            opacity: 0.16
        }
        Rectangle {
            width: parent.width * 0.32
            height: width
            radius: width / 2
            anchors.centerIn: parent
            color: "#07545B"
            opacity: 0.10
        }
        Canvas {
            anchors.fill: parent
            opacity: 0.16
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = "#174157"
                ctx.lineWidth = 1
                var step = 36
                for (var x = 0; x <= width; x += step) {
                    ctx.beginPath()
                    ctx.moveTo(x, 0)
                    ctx.lineTo(x, height)
                    ctx.stroke()
                }
                for (var y = 0; y <= height; y += step) {
                    ctx.beginPath()
                    ctx.moveTo(0, y)
                    ctx.lineTo(width, y)
                    ctx.stroke()
                }
            }
        }
    }

    Rectangle {
        id: topBar
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: 72
        color: "#081522"
        border.color: "#1A4358"
        border.width: 1

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 28
            anchors.rightMargin: 24
            spacing: 18

            Rectangle {
                Layout.preferredWidth: 42
                Layout.preferredHeight: 42
                radius: 21
                color: "#0D2C3D"
                border.color: holo.cyan
                border.width: 1
                Text {
                    anchors.centerIn: parent
                    text: "A"
                    color: "#DDFBFF"
                    font.pixelSize: 22
                    font.bold: true
                }
            }

            ColumnLayout {
                spacing: 1
                Text {
                    text: "ARTEM INDUSTRIES"
                    color: "#E8F8FF"
                    font.pixelSize: 15
                    font.bold: true
                    font.letterSpacing: 2.4
                }
                Text {
                    text: "J.A.R.V.I.S.  /  SPATIAL INTERFACE PROTOTYPE"
                    color: holo.dim
                    font.pixelSize: 9
                    font.letterSpacing: 1.5
                }
            }

            Item { Layout.fillWidth: true }

            Rectangle {
                Layout.preferredWidth: 9
                Layout.preferredHeight: 9
                radius: 5
                color: holo.teal
                SequentialAnimation on opacity {
                    loops: Animation.Infinite
                    NumberAnimation { to: 0.35; duration: 900 }
                    NumberAnimation { to: 1.0; duration: 900 }
                }
            }
            Text {
                text: "VISUAL DEMO MODE"
                color: holo.teal
                font.pixelSize: 10
                font.bold: true
                font.letterSpacing: 1.1
            }
            Text {
                text: holo.clockValue
                color: "#C2E8F5"
                font.pixelSize: 13
                font.family: "monospace"
            }
            ToolButton {
                text: "СКРЫТЬ HUD"
                onClicked: holo.hide()
                contentItem: Text {
                    text: parent.text
                    color: "#A9CFDF"
                    font.pixelSize: 10
                    font.bold: true
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    radius: 8
                    color: parent.down ? "#18445A" : "#0B1E2B"
                    border.color: "#28556B"
                }
            }
        }
    }

    Item {
        id: stage
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: topBar.bottom
        anchors.bottom: bottomBar.top

        // This is a monitor-based HUD prototype. Panels can be repositioned
        // with their title bars; camera/hand tracking is a later integration.
        Rectangle {
            id: leftPanel
            x: 24
            y: 24
            width: 246
            height: 278
            color: "#0A1A27"
            opacity: 0.94
            border.color: "#286078"
            border.width: 1
            radius: 12

            Rectangle {
                id: leftTitle
                width: parent.width
                height: 38
                color: "#102A3A"
                radius: 12
                Text {
                    anchors.left: parent.left
                    anchors.leftMargin: 14
                    anchors.verticalCenter: parent.verticalCenter
                    text: "ПЛАН МОДУЛЕЙ · ДЕМО"
                    color: holo.cyan
                    font.pixelSize: 10
                    font.bold: true
                    font.letterSpacing: 1.1
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.SizeAllCursor
                    drag.target: leftPanel
                    drag.axis: Drag.XAndYAxis
                    drag.minimumX: 0
                    drag.maximumX: stage.width - leftPanel.width
                    drag.minimumY: 0
                    drag.maximumY: stage.height - leftPanel.height
                }
            }

            Column {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: leftTitle.bottom
                anchors.margins: 14
                spacing: 13

                Repeater {
                    model: [
                        { name: "VOICE ENGINE", state: "READY", level: 0.92 },
                        { name: "LOCAL LLM", state: "CONNECTED", level: 0.78 },
                        { name: "MEMORY CORE", state: "STANDBY", level: 0.64 },
                        { name: "VISION SYSTEM", state: "NOT CONNECTED", level: 0.12 }
                    ]
                    delegate: Column {
                        width: leftPanel.width - 28
                        spacing: 5
                        Row {
                            width: parent.width
                            Text {
                                text: modelData.name
                                color: "#C8E6F1"
                                font.pixelSize: 9
                                font.bold: true
                            }
                            Item { width: Math.max(0, parent.width - 160); height: 1 }
                            Text {
                                text: modelData.state
                                color: index === 3 ? "#D5A76B" : holo.teal
                                font.pixelSize: 8
                            }
                        }
                        Rectangle {
                            width: parent.width
                            height: 4
                            radius: 2
                            color: "#142D3B"
                            Rectangle {
                                width: parent.width * modelData.level
                                height: parent.height
                                radius: 2
                                color: index === 3 ? "#B68A55" : "#43B9D7"
                            }
                        }
                    }
                }
            }
        }

        Rectangle {
            id: rightPanel
            x: stage.width - width - 24
            y: 24
            width: 250
            height: 278
            color: "#0A1A27"
            opacity: 0.94
            border.color: "#286078"
            border.width: 1
            radius: 12

            Rectangle {
                id: rightTitle
                width: parent.width
                height: 38
                color: "#102A3A"
                radius: 12
                Text {
                    anchors.left: parent.left
                    anchors.leftMargin: 14
                    anchors.verticalCenter: parent.verticalCenter
                    text: "ДЕМО-ТЕЛЕМЕТРИЯ"
                    color: holo.cyan
                    font.pixelSize: 10
                    font.bold: true
                    font.letterSpacing: 1.1
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.SizeAllCursor
                    drag.target: rightPanel
                    drag.axis: Drag.XAndYAxis
                    drag.minimumX: 0
                    drag.maximumX: stage.width - rightPanel.width
                    drag.minimumY: 0
                    drag.maximumY: stage.height - rightPanel.height
                }
            }

            Column {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: rightTitle.bottom
                anchors.margins: 14
                spacing: 15

                Repeater {
                    model: [
                        { label: "CPU LOAD", value: "24%", level: 0.24 },
                        { label: "MEMORY", value: "61%", level: 0.61 },
                        { label: "GPU LOAD", value: "38%", level: 0.38 },
                        { label: "NETWORK", value: "NOMINAL", level: 0.72 }
                    ]
                    delegate: Column {
                        width: rightPanel.width - 28
                        spacing: 5
                        Row {
                            width: parent.width
                            Text {
                                text: modelData.label
                                color: "#C8E6F1"
                                font.pixelSize: 9
                                font.bold: true
                            }
                            Item { width: Math.max(0, parent.width - 125); height: 1 }
                            Text {
                                text: modelData.value
                                color: holo.teal
                                font.pixelSize: 9
                            }
                        }
                        Rectangle {
                            width: parent.width
                            height: 4
                            radius: 2
                            color: "#142D3B"
                            Rectangle {
                                width: parent.width * modelData.level
                                height: parent.height
                                radius: 2
                                color: "#43B9D7"
                            }
                        }
                    }
                }
            }
        }

        // Central animated reactor. It is a visual centerpiece, not a sensor
        // readout; live telemetry will be connected after the UI prototype.
        Item {
            id: reactor
            width: Math.min(500, stage.width * 0.47, stage.height * 0.78)
            height: width
            anchors.centerIn: parent

            Rectangle {
                anchors.centerIn: parent
                width: parent.width * 0.98
                height: width
                radius: width / 2
                color: "transparent"
                border.color: "#1A5974"
                border.width: 1
                opacity: 0.55
            }

            Item {
                id: outerOrbit
                anchors.fill: parent
                RotationAnimation on rotation {
                    from: 0
                    to: 360
                    duration: 42000
                    loops: Animation.Infinite
                }
                Repeater {
                    model: 3
                    delegate: Rectangle {
                        width: outerOrbit.width * 0.92
                        height: outerOrbit.height * (0.25 + index * 0.07)
                        radius: height / 2
                        anchors.centerIn: parent
                        rotation: index * 60
                        color: "transparent"
                        border.color: index === 0 ? "#65E7FF" : "#287A9B"
                        border.width: index === 0 ? 1.7 : 1
                        opacity: index === 0 ? 0.78 : 0.42
                    }
                }
                Repeater {
                    model: 12
                    delegate: Rectangle {
                        width: 4
                        height: 4
                        radius: 2
                        color: index % 3 === 0 ? "#D9FBFF" : "#57B9DB"
                        x: outerOrbit.width / 2 +
                           Math.cos(index * Math.PI / 6) * outerOrbit.width * 0.47 - width / 2
                        y: outerOrbit.height / 2 +
                           Math.sin(index * Math.PI / 6) * outerOrbit.height * 0.47 - height / 2
                    }
                }
            }

            Item {
                width: parent.width * 0.73
                height: width
                anchors.centerIn: parent
                RotationAnimation on rotation {
                    from: 360
                    to: 0
                    duration: 26000
                    loops: Animation.Infinite
                }
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * 0.94
                    height: width
                    radius: width / 2
                    color: "transparent"
                    border.color: "#3D9BB8"
                    border.width: 1
                    opacity: 0.7
                }
                Rectangle {
                    width: 9
                    height: 9
                    radius: 5
                    color: "#D9FCFF"
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 0
                }
            }

            Rectangle {
                id: coreGlow
                width: parent.width * 0.50
                height: width
                radius: width / 2
                anchors.centerIn: parent
                color: "#0D7797"
                opacity: 0.20
                SequentialAnimation on opacity {
                    loops: Animation.Infinite
                    NumberAnimation { to: 0.36; duration: 1600 }
                    NumberAnimation { to: 0.16; duration: 1600 }
                }
            }

            Rectangle {
                width: parent.width * 0.37
                height: width
                radius: width / 2
                anchors.centerIn: parent
                color: "#082537"
                border.color: holo.cyan
                border.width: 2
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * 0.72
                    height: width
                    radius: width / 2
                    color: "#0E4B66"
                    border.color: "#B6F7FF"
                    border.width: 1
                }
                Text {
                    anchors.centerIn: parent
                    text: "J"
                    color: "#E7FCFF"
                    font.pixelSize: 44
                    font.bold: true
                    font.letterSpacing: 3
                }
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: parent.bottom
                anchors.topMargin: -26
                text: "J.A.R.V.I.S.  //  CORE"
                color: "#9BDFF0"
                font.pixelSize: 11
                font.bold: true
                font.letterSpacing: 2.0
            }
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 20
            width: Math.min(440, parent.width * 0.42)
            height: 54
            radius: 10
            color: "#091A27"
            opacity: 0.94
            border.color: "#24566D"
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 16
                anchors.rightMargin: 16
                spacing: 12
                Rectangle {
                    width: 7
                    height: 7
                    radius: 4
                    color: holo.teal
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Text {
                        text: "ГОЛОСОВОЙ КАНАЛ"
                        color: "#80B5C9"
                        font.pixelSize: 8
                        font.bold: true
                        font.letterSpacing: 1.0
                    }
                    Text {
                        text: jarvis.caption
                        color: "#E0F5FC"
                        font.pixelSize: 10
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }
                }
                Text {
                    text: jarvis.speaking ? "SPEAKING" : (jarvis.muted ? "MUTED" : "STANDBY")
                    color: jarvis.muted ? "#E99A9A" : holo.teal
                    font.pixelSize: 8
                    font.bold: true
                }
            }
        }
    }

    Rectangle {
        id: bottomBar
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 48
        color: "#07131E"
        border.color: "#183B50"
        border.width: 1

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 24
            anchors.rightMargin: 24
            spacing: 22
            Text {
                text: "ARTEM INDUSTRIES"
                color: "#6F91A3"
                font.pixelSize: 9
                font.letterSpacing: 1.3
            }
            Text {
                text: "VISUAL PROTOTYPE 01"
                color: "#4F7183"
                font.pixelSize: 9
                font.letterSpacing: 1.1
            }
            Item { Layout.fillWidth: true }
            Text {
                text: "SAMPLE VALUES — NOT LIVE SENSORS"
                color: "#527D91"
                font.pixelSize: 9
                font.letterSpacing: 1.0
            }
            Text {
                text: "CAMERA TRACKING: NOT ENABLED"
                color: "#BE9A67"
                font.pixelSize: 9
                font.bold: true
            }
        }
    }
}
