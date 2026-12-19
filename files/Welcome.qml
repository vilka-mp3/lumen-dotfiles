import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
ShellRoot {
    id:boot
    property bool desktopReady:false
    property bool lit:false
    function finish(){
        if(lit && desktopReady && !handoff.running)handoff.start()
    }
    // Keep only a non-interactive bottom layer while the real wallpaper maps.
    // No focus, input mask or dependency on the critical login path.
    Process {
        id:probe;command:[Quickshell.env("HOME")+"/.local/bin/lumen","prime"]
        running:true
        onExited:{boot.desktopReady=true;boot.finish()}
    }
    Timer {running:true;interval:1750;onTriggered:{boot.desktopReady=true;boot.finish()}}
    Timer {running:true;interval:2150;onTriggered:Qt.quit()}
    PanelWindow {
        id:screen
        readonly property bool fast:Quickshell.env("LUMEN_MOTION")==="quick"
        WlrLayershell.layer:WlrLayer.Bottom
        WlrLayershell.namespace:"lumen-welcome"
        WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
        exclusionMode:ExclusionMode.Ignore
        mask:Region {}
        anchors {left:true;top:true;right:true;bottom:true}
        color:"transparent"
        Rectangle {
            id:pass;anchors.fill:parent;color:"#08080b"
            Image {
                id:cover;source:Quickshell.env("LUMEN_COVER");fillMode:Image.PreserveAspectCrop
                anchors.fill:parent;sourceSize.width:2048;opacity:.07;scale:1.04
                asynchronous:true;onStatusChanged:if(status===Image.Ready)light.start()
            }
            Rectangle {
                anchors.fill:parent
                gradient:Gradient {
                    orientation:Gradient.Horizontal
                    GradientStop {position:0;color:"#ba08080b"}
                    GradientStop {position:.67;color:"#0008080b"}
                }
                opacity:1-cover.opacity
            }
            Item {
                anchors.centerIn:parent
                width:86*Math.max(.65,Math.min(screen.height/900,screen.width/1370));height:width
                opacity:(1-cover.opacity)*.9;rotation:cover.opacity*16
                Repeater {model:3
                    Rectangle {
                        anchors.centerIn:parent;width:parent.width;height:parent.height*(.39+.08*index)
                        radius:height/2;rotation:60*index-32;color:"transparent";border.width:1
                        border.color:index===0?(Quickshell.env("LUMEN_ACCENT")||"#fc748b"):"#9deadee2"
                    }
                }
                Text {anchors.centerIn:parent;text:"✦";color:Quickshell.env("LUMEN_ACCENT")||"#fc748b";font.pixelSize:parent.width*.39}
            }
        }
        SequentialAnimation {
            id:light
            ParallelAnimation {
                NumberAnimation {target:cover;property:"opacity"; to:1; duration:screen.fast?220:440;easing.type:Easing.OutCubic}
                NumberAnimation {target:cover;property:"scale"; to:1; duration:screen.fast?220:440;easing.type:Easing.OutCubic}
            }
            ScriptAction {script:{boot.lit=true;boot.finish()}}
        }
        SequentialAnimation {
            id:handoff
            NumberAnimation {target:pass;property:"opacity";to:0;duration:screen.fast?135:245;easing.type:Easing.InOutQuad}
            ScriptAction {script:Qt.quit()}
        }
    }
}
