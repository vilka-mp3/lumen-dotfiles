import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
ShellRoot {
    id:host
    FileView {id:json;path:Quickshell.env("HOME")+"/.cache/lumen/studio.json";blockLoading:true}
    PanelWindow {
        id:win
        color:"transparent"
        WlrLayershell.layer:WlrLayer.Overlay
        WlrLayershell.namespace:"lumen-studio"
        WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive
        exclusionMode:ExclusionMode.Ignore
        anchors {top:true;bottom:true;left:true;right:true}
        Rectangle {anchors.fill:parent;color:"#b907060a";opacity:sheet.entered?1:0;Behavior on opacity{NumberAnimation{duration:sheet.duration}}}
        MouseArea {anchors.fill:parent;onClicked:Qt.quit()}
        Studio {
            id:sheet
            onDialKeyChanged:{
                clockImage=""
                if(dialKey)deferClock.restart()
            }
            Timer {
                id:deferClock;interval:65
                onTriggered:{
                    if(!sheet.dialKey)return
                    if(renderer.running){restart();return}
                    renderer.key=sheet.dialKey
                    renderer.running=true
                }
            }
            Process {
                id:renderer
                property string key:""
                command:["/usr/bin/python3",Quickshell.env("HOME")+"/.local/share/lumen/dial.py","--preview",key.slice(0,7),key.slice(7)]
                stdout:StdioCollector {
                    onStreamFinished:if(sheet.dialKey===renderer.key)sheet.clockImage=text.trim()
                }
            }
            anchors.fill:parent
            Component.onCompleted:open(JSON.parse(json.text()))
            onRequested:(payload,selection)=>{
                Quickshell.execDetached([dataSet.bin,"settings",payload,selection])
                Qt.quit()
            }
            onDetails:{Quickshell.execDetached([dataSet.bin,"folder"]);Qt.quit()}
            onCloseRequested:Qt.quit()
        }
    }
}
