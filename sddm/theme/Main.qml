import QtQuick
import QtQuick.Window

// SDDM provides the user list, session list and authentication backend.
Rectangle {
    id: root
    width: Screen.width; height: Screen.height
    color: "#07070a"
    clip: true
    readonly property real u: Math.max(0.65, Math.min(height/900, width/1370))
    readonly property string serif: "Noto Serif"
    readonly property string sans: "Adwaita Sans"
    property color ink: "#f8f5f2"
    property color accent: "#fc748b"
    readonly property bool reduced: typeof config !== "undefined" && String(config.reducedMotion) === "true"
    property int chosen: typeof sessionModel !== "undefined" ? Math.max(0,sessionModel.lastIndex) : 0
    property int who: typeof userModel !== "undefined" ? Math.max(0,userModel.lastIndex) : 0
    property bool busy: false
    readonly property bool canSwitch: typeof keyboard!=="undefined" && keyboard.enabled && keyboard.layouts.length>0
    property real intro: 0
    property real closeAmount: busy ? 1 : 0
    property var stamp: new Date()
    readonly property string account: users.count ? (users.currentItem ? users.currentItem.loginName : "") : username.text
    function focusInput() {
        if (!users.count && !username.text) username.forceActiveFocus()
        else password.forceActiveFocus()
    }
    onActiveFocusChanged: if(activeFocus) focusInput()
    Behavior on closeAmount {NumberAnimation{duration: root.reduced ? 0 : 210; easing.type: Easing.InOutCubic}}
    Component.onCompleted: {
        focusInput()
        if (reduced) intro = 1
        else reveal.start()
    }
    Timer {interval: 1000; repeat: true; running: true; onTriggered: root.stamp=new Date()}
    Timer {id: guard; interval: 12000; onTriggered: root.busy=false}
    NumberAnimation {id: reveal; target: root; property: "intro"; to: 1; duration: 780; easing.type:Easing.OutCubic}
    ListView {
        id: users; width:1; height:1; opacity:0; currentIndex: root.who
        model: typeof userModel !== "undefined" ? userModel : null
        delegate: Item {width:1; height:1; property string loginName: model.name || ""}
    }
    ListView {
        id: sessions; width:1; height:1; opacity:0; currentIndex: root.chosen
        model: typeof sessionModel !== "undefined" ? sessionModel : null
        delegate: Item {width:1; height:1; property string label: model.name || ""}
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "#17171e" }
            GradientStop { position: 1; color: "#454752" }
        }
    }
    Image {
        anchors.fill: parent; fillMode: Image.PreserveAspectCrop
        source: typeof config !== "undefined" && config.background ? Qt.resolvedUrl(config.background) : ""
        asynchronous:true
        sourceSize.width: Math.min(2560,root.width*1.1)
        scale: 1 + (1-root.intro)*.046 + root.closeAmount*.026
        opacity: status===Image.Ready ? root.intro*(1-root.closeAmount*.83) : 0
        Behavior on opacity {enabled: !reveal.running && !root.busy && !root.reduced; NumberAnimation{duration:220}}
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop {position:0; color:"#f509090e"}
            GradientStop {position:.28; color:"#cd0a090f"}
            GradientStop {position:.59; color:"#4608060c"}
            GradientStop {position:1;color:"#0c000000"}
        }
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop {position:0;color:"#4b030307"}
            GradientStop {position:.42;color:"transparent"}
            GradientStop {position:.8;color:"#24030508"}
            GradientStop {position:1;color:"#bd070609"}
        }
    }
    MouseArea {anchors.fill: parent; onClicked: password.forceActiveFocus()}

    Item {
        id: type
        width: 369; height: 660
        x: Math.round(root.width*.084+(root.intro-1)*32*root.u)
        y: Math.round((root.height-height*root.u)/2)
        transformOrigin: Item.TopLeft
        scale:root.u
        opacity: root.intro*(1-root.closeAmount)
        Item {
            id: sigil; width:66; height:66; x:-4; y:5
            rotation: -32+65*(1-root.intro)
            Repeater {
                model:3
                Rectangle {
                    anchors.centerIn:parent; width:70; height:28+index*7
                    color:"transparent"; border.width:1; border.color: index===0 ? root.accent : "#9deadee2"
                    radius:height/2; rotation:index*60
                }
            }
            Text {anchors.centerIn:parent; text:"✦"; color:root.accent; font.pixelSize:29; rotation:32}
        }
        Text {
            x:83; y:15; text:"Lumen"; font.family:root.serif; font.italic:true; font.pixelSize:26; color:root.ink
        }
        Text {x:86; y:52; text:"月  蝕"; color: root.accent; font.family:"Noto Serif CJK JP"; font.pixelSize:12; font.letterSpacing:4}
        Text {
            y:144; x:-7; font.family:root.serif; font.weight:Font.Light
            font.pixelSize:108; font.letterSpacing:-5; color:root.ink
            text: Qt.formatTime(root.stamp,"HH:mm")
        }
        Row {
            y:301; spacing:13
            Rectangle {y:9; width:31; height:1; color:root.accent}
            Text {text:Qt.locale("ru_RU").toString(root.stamp,"dddd, d MMMM"); font.family:root.sans; font.pixelSize:16; font.letterSpacing:1.6; color:root.ink}
        }
        Item {
            id: form; y:415; width:338; height:138
            Text {
                visible: users.count > 0
                id: userLabel; text:root.account; color:accountMouse.containsMouse ? root.accent : root.ink
                font.family:root.sans; font.pixelSize:18; font.weight:Font.DemiBold
                width:225; elide:Text.ElideRight; textFormat:Text.PlainText
                MouseArea {
                    id:accountMouse; anchors.fill:parent; enabled: users.count>1 && !root.busy
                    cursorShape:Qt.PointingHandCursor; hoverEnabled:true
                    onClicked: {root.who=(root.who+1)%users.count;password.clear();password.forceActiveFocus()}
                }
            }
            TextInput {
                id: username
                visible: !users.count
                width: 225; clip: true; color: root.ink; readOnly: root.busy
                font.family: root.sans; font.pixelSize: 18
                onAccepted: password.forceActiveFocus()
                onTextChanged: password.clear()
                Text {
                    visible: !username.text
                    text: "Логин"; color: "#d0ede8e7"; font: username.font
                }
            }
            Text {
                anchors.right:parent.right; y:3
                text: (typeof keyboard !== "undefined" && keyboard.capsLock ? "Caps Lock   " : "") +
                      (root.canSwitch && keyboard.layouts[keyboard.currentLayout] ?
                           keyboard.layouts[keyboard.currentLayout].shortName.toUpperCase() : "")
                MouseArea {
                    anchors.fill:parent; anchors.margins:-5
                    enabled:root.canSwitch; cursorShape:Qt.PointingHandCursor
                    onClicked:{
                        keyboard.currentLayout=(keyboard.currentLayout+1)%keyboard.layouts.length
                        password.forceActiveFocus()
                    }
                }
                font.family:root.sans; font.pixelSize:14; color:root.accent
            }
            Rectangle {
                y:88; height:1; width:parent.width; color:"#75ffffff"
                Rectangle {height:2; width:password.length===0 ? 20 : parent.width; color:root.accent
                    Behavior on width {NumberAnimation {duration:root.reduced?0:240; easing.type:Easing.OutCubic}}
                }
            }
            TextInput {
                id:password; objectName:"loginInput"
                x:0; y:32; width:280; height:55
                verticalAlignment:TextInput.AlignVCenter
                focus:true; clip:true; readOnly:root.busy
                echoMode: TextInput.Password; passwordCharacter:"●"
                color:root.ink; font.pixelSize:13; font.letterSpacing:6
                inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                cursorVisible: length>0 && activeFocus
                onAccepted: root.submit()
                Keys.onEscapePressed: clear()
                onTextChanged: {
                    if(length>0) { errorMsg.text=""; if(!root.reduced) pulse.restart() }
                }
                Text {
                    anchors.verticalCenter:parent.verticalCenter; visible:password.length===0
                    text:"Пароль"; color:"#d0ede8e7"; font.family:root.sans; font.pixelSize:18
                }
            }
            Rectangle {
                id: enter; width:39; height:39; radius:20; y:38; anchors.right:parent.right
                color: enterMouse.containsMouse || password.length ? root.accent : "transparent"
                border.color:root.accent; border.width:1
                Text {anchors.centerIn:parent; text:"→"; color: enterMouse.containsMouse || password.length ? "#111014":root.accent; font.pixelSize:22}
                MouseArea {id:enterMouse; anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor; onClicked:root.submit()}
                SequentialAnimation {
                    id:pulse
                    NumberAnimation {target:enter;property:"scale"; to:0.85; duration:58}
                    NumberAnimation {target:enter;property:"scale"; to:1; duration:174; easing.type:Easing.OutBack}
                }
            }
            Text {id:errorMsg; objectName:"loginError"; y:103; color:"#ff8592"; font.family:root.sans; font.pixelSize:15}
            SequentialAnimation {
                id:shake
                NumberAnimation {target:form;property:"x";to:-7;duration:60}
                NumberAnimation {target:form;property:"x";to:5;duration:75}
                NumberAnimation {target:form;property:"x";to:0;duration:80}
            }
        }
        Row {
            y:636; spacing:24
            Repeater {
                model:3
                Text {
                    text: index===0 ? (sessions.currentItem ? sessions.currentItem.label : "Сеанс") :
                          index===1 ? "Перезапуск" : "Выключить"
                    width:index===0 ? Math.min(153,implicitWidth) : implicitWidth
                    color:action.containsMouse ? root.accent : "#dbf4eeee"; font.family:root.sans; font.pixelSize:14
                    textFormat:Text.PlainText; elide:Text.ElideRight
                    MouseArea {
                        id:action; anchors.fill:parent; anchors.margins:-6; hoverEnabled:true
                        cursorShape:Qt.PointingHandCursor
                        onClicked: {
                            if(index===0 && sessions.count) root.chosen=(root.chosen+1)%sessions.count
                            else if(index===1 && typeof sddm!=="undefined") sddm.reboot()
                            else if(index===2 && typeof sddm!=="undefined") sddm.powerOff()
                            password.forceActiveFocus()
                        }
                    }
                }
            }
        }
    }
    Item {
        anchors.right:parent.right; anchors.bottom:parent.bottom
        anchors.margins:root.u*53; width:root.u*124; height:root.u*19; opacity:type.opacity
        Row {
            anchors.right:parent.right; spacing:3*root.u
            Repeater {model:24; Rectangle {
                height:(index%6===0?18:8)*root.u; width:index%6===0?2:1
                color:index===0?root.accent:root.ink; opacity:index%6===0?1:.6
            }}
        }
    }
    Item {
        anchors.centerIn:parent; width:86*root.u; height:width
        visible:root.busy && !root.reduced
        opacity:root.closeAmount*.85
        rotation: (1-root.closeAmount)*72
        Repeater {
            model:3
            Rectangle {
                anchors.centerIn:parent
                width:parent.width*(1+.18*(1-root.closeAmount))
                height:parent.height*(.39+.08*index)
                radius:height/2; rotation:60*index-32
                color:"transparent"; border.width:1; border.color:index===0 ? root.accent : "#9deadee2"
            }
        }
        Text {anchors.centerIn:parent;text:"✦";color:root.accent;font.pixelSize:root.u*34}
    }
    function submit(){
        if(!sessions.count || !password.length || busy || !account || typeof sddm==="undefined") return
        busy=true; guard.restart()
        sddm.login(account,password.text,chosen)
        password.clear()
    }
    Connections {
        target: typeof sddm !== "undefined" ? sddm : null
        function onLoginFailed(){
            guard.stop(); root.busy=false; password.clear()
            errorMsg.text="Не удалось войти. Проверь раскладку."
            password.forceActiveFocus()
            if(!root.reduced) shake.restart()
        }
        function onLoginSucceeded(){guard.stop();root.busy=true}
    }
}
