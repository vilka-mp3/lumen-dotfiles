import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
ShellRoot {
    id:shell
    readonly property bool fast:Quickshell.env("LUMEN_MOTION")==="quick"
    FileView {id:signalFile;path:Quickshell.env("LUMEN_READY");preload:false;printErrors:false}
    Timer {running:true;interval:1900;onTriggered:Qt.quit()}
    PanelWindow {
        id:win
        color:"transparent"
        anchors {top:true;bottom:true;left:true;right:true}
        exclusionMode:ExclusionMode.Ignore
        WlrLayershell.namespace:"lumen-transition"
        WlrLayershell.layer:WlrLayer.Bottom
        WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
        mask:Region {}
        function showIfReady(){
            if(nextFrame.status===Image.Ready && previous.status===Image.Ready && !run.running) {
                disk.visible=true
                run.start()
            }
        }
        Image {id:previous;visible:false;sourceSize.width:2048;source:Quickshell.env("LUMEN_OLD");asynchronous:true;onStatusChanged:if(status===Image.Ready)win.showIfReady()}
        Image {id:nextFrame;visible:false;sourceSize.width:2048;source:Quickshell.env("LUMEN_NEW");asynchronous:true;onStatusChanged:if(status===Image.Ready)win.showIfReady()}
        ShaderEffect {
            id:disk;anchors.fill:parent;visible:false
            property variant frameA:previous
            property variant frameB:nextFrame
            property real progress:0
            property real ratio:width/Math.max(1,height)
            property real aspectA:previous.implicitWidth/Math.max(1,previous.implicitHeight)
            property real aspectB:nextFrame.implicitWidth/Math.max(1,nextFrame.implicitHeight)
            property color lineColor:Quickshell.env("LUMEN_ACCENT") || "#fc7288"
            fragmentShader:"eclipse.frag.qsb"
        }
        SequentialAnimation {
            id:run
            PauseAnimation{duration:35}
            ScriptAction{script:signalFile.setText("1")}
            NumberAnimation{target:disk;property:"progress";to:1;duration:shell.fast?315:720;easing.type:Easing.InOutCubic}
            NumberAnimation{target:disk;property:"opacity";to:0;duration:shell.fast?160:290;easing.type:Easing.InOutQuad}
            ScriptAction{script:Qt.quit()}
        }
    }
}
