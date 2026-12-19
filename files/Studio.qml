import QtQuick

FocusScope {
    id: root
    property var dataSet: ({})
    property var allReels: dataSet.items || []
    property var stars: dataSet.stars || []
    property string group: "all"
    property var reels: group==="all" ? allReels :
        group==="stars" ? allReels.filter(r=>stars.includes(r.id)) : allReels.filter(r=>r.group===group)
    property bool full: false
    property int idx: -1
    property bool entered: false
    property bool busy: false
    property bool ready: false
    property bool changed: false
    property string fault: ""
    property string tone: dataSet.tone || "film"
    property string motion: dataSet.motion || "cinema"
    property string clock: dataSet.clock || "auto"
    property string vinyl: dataSet.vinyl || "on"
    property string live: dataSet.live || "on"
    property string eco: dataSet.eco || "on"
    property string login: dataSet.login || "on"
    property var reel: idx>=0 && idx<reels.length ? reels[idx] : null
    readonly property color ink: "#f6f1f0"
    readonly property color soft: "#bbb3ba"
    readonly property string previewColor: tone==="ink" ? "#e7e5df" : ((tone==="vivid" && reel && reel.vivid) || (reel && reel.hue) || dataSet.accent || "#ff839a")
    property color ac: previewColor
    property string clockImage: ""
    readonly property int corner: clock==="left"?0:clock==="right"?1:((reel && reel.corner)||0)
    readonly property bool ownClock: !!(reel && reel.sceneClock && live==="on" && clock==="auto")
    readonly property bool brightZone: !!(reel && reel.levels && reel.levels[corner])
    readonly property string dialKey: full && clock!=="off" && !ownClock ? previewColor + (brightZone?"1":"0") : ""
    function moveClock(){
        const modes=["auto","left","right","off"]
        clock=modes[(modes.indexOf(clock)+1)%modes.length]
    }
    readonly property bool heart: !!reel && stars.includes(reel.id)
    readonly property color bg: Qt.tint("#101014",Qt.rgba(ac.r,ac.g,ac.b,.028))
    readonly property color line: "#36d9c6d6"
    readonly property string sans: "Adwaita Sans"
    readonly property string serif: "Noto Serif"
    readonly property string mono: "JetBrainsMono Nerd Font"
    readonly property int duration: motion==="reduced"?0:motion==="quick"?110:240
    signal closeRequested()
    signal requested(string payload,string selection)
    signal details()
    Behavior on ac {ColorAnimation{duration:root.duration}}
    function open(d){
        dataSet=d
        idx=reels.findIndex(r=>r.id===(d.preview||d.current))
        changed=!!reel && reel.id!==d.current
        entered=true
        forceActiveFocus()
    }
    function select(i){
        if(!reels.length || busy)return
        idx=(i+reels.length)%reels.length
        changed=reel.id!==dataSet.current
        fault=""
        strip.positionViewAtIndex(idx,ListView.Contain)
    }
    function filter(kind) {
        if (kind===group || busy)return
        let last=reel ? reel.id : dataSet.current
        group=kind
        if (!reels.length) {group="all";return}
        select(Math.max(0,reels.findIndex(r=>r.id===last)))
    }
    function favorite() {
        if (!reel || busy)return
        let k=reel.id
        if (group==="stars" && heart)filter("all")
        stars=stars.includes(k) ? stars.filter(t=>t!==k) : stars.concat([k])
    }
    function apply(){
        if(busy)return
        busy=true
        const incoming=reel && reel.id==="incoming" ? dataSet.incoming : undefined
        requested(JSON.stringify({tone,clock,vinyl,live,motion,login,eco,stars,incoming}),changed && reel ? reel.id : "")
    }
    Keys.onPressed: e=>{
        if(e.key===Qt.Key_Escape){if(full)full=false;else closeRequested()}
        else if(e.key===Qt.Key_Space)full=!full
        else if(full && e.key===Qt.Key_Tab)moveClock()
        else if(e.key===Qt.Key_F || String(e.text).toLowerCase()==="а")favorite()
        else if(e.key===Qt.Key_Left)select(idx-1)
        else if(e.key===Qt.Key_Right)select(idx+1)
        else if(e.key===Qt.Key_Return || e.key===Qt.Key_Enter)apply()
        else return
        e.accepted=true
    }
    focus:true

    component Caption: Text {
        font.family:root.sans; color:root.ink; font.pixelSize:16
        textFormat:Text.PlainText
    }
    component Hit: MouseArea {
        anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor
        enabled:!root.busy
    }
    component Choice: Item {
        required property string field
        required property var options
        required property var values
        property int active:values.indexOf(root[field])
        width:320; height:41
        Rectangle {anchors.fill:parent; color:"#0d0c10";radius:8;border.width:1;border.color:"#1aeee6f0"}
        Rectangle {
            width:(parent.width-8)/options.length; height:parent.height-8; radius:6
            x:4+Math.max(0,active)*width;y:4;color:Qt.rgba(root.ac.r,root.ac.g,root.ac.b,.17)
            Behavior on x{NumberAnimation{duration:root.duration;easing.type:Easing.OutCubic}}
        }
        Row {
            x:4
            Repeater {
                model:options
                Item {
                    width:(parent.parent.width-8)/options.length;height:41
                    Caption {anchors.centerIn:parent;text:modelData; font.pixelSize:14; font.weight:active===index?Font.Bold:Font.Normal;color:active===index?root.ac:hit.containsMouse?root.ink:root.soft}
                    Hit {id:hit;onClicked:root[field]=values[index]}
                }
            }
        }
    }
    component SwitchLine: Item {
        required property string field
        required property string label
        property bool onState: root[field]==="on"
        width:320;height:37
        Caption {anchors.verticalCenter:parent.verticalCenter; text:label;font.pixelSize:15;color:hover.containsMouse?root.ac:root.ink}
        Rectangle {
            anchors.right:parent.right; anchors.verticalCenter:parent.verticalCenter; width:38;height:20;radius:10
            color:onState?root.ac:"#413e46"
            Behavior on color{ColorAnimation{duration:root.duration}}
            Rectangle {
                height:14;width:14;radius:7;color:onState?root.bg:root.ink;y:3;x:onState?21:3
                Behavior on x{NumberAnimation{duration:root.duration;easing.type:Easing.OutCubic}}
            }
        }
        Hit {id:hover;onClicked:root[field]=onState?"off":"on"}
    }
    Rectangle {
        id: sheet
        MouseArea {anchors.fill:parent}
        anchors.centerIn:parent; width:1120;height:654; radius:19;color:root.bg
        border.color:"#59ebe5e7";border.width:1
        scale:Math.min(1,root.width/1124,root.height/658)*(root.entered && !root.full?1:.96)
        opacity:root.entered && !root.full?1:0
        enabled:!root.full
        Behavior on scale{NumberAnimation{duration:root.duration;easing.type:Easing.OutCubic}}
        Behavior on opacity{NumberAnimation{duration:root.duration}}
        Item {
            id:hero
            x:20; y:20; width:689; height:395
            clip:true
            Rectangle {anchors.fill:parent;color:"#08070a"}
            Image {
                id:wall;anchors.fill:parent;source:root.reel?root.reel.cover:root.dataSet.picture||""
                fillMode:Image.PreserveAspectCrop;sourceSize.width:1200
                asynchronous:true;retainWhileLoading:true
                onStatusChanged:if(status===Image.Ready && root.duration)zoom.restart()
                NumberAnimation {id:zoom;target:wall;property:"scale";from:1.04;to:1;duration:root.duration*2;easing.type:Easing.OutCubic}
            }
            Rectangle {
                anchors.fill:parent
                gradient:Gradient {
                    GradientStop {position:0;color:"#d4050406"}
                    GradientStop {position:.28;color:"#00050406"}
                    GradientStop {position:.58;color:"#00050406"}
                    GradientStop {position:1;color:"#e1070608"}
                }
            }
            Row {
                x:25;y:21;spacing:10
                Item {
                    width:43;height:44
                    Repeater {model:3;Rectangle{anchors.centerIn:parent;rotation:index*60-28;width:44;height:16+index*4;radius:11;color:"transparent";border.color:index?root.ink:root.ac}}
                    Caption {anchors.centerIn:parent;text:"✦";color:root.ac;font.pixelSize:19}
                }
                Caption {y:3;text:"Lumen";font.family:root.serif;font.pixelSize:25;font.italic:true}
            }
            Caption {anchors.right:parent.right;anchors.rightMargin:27;y:28;font.family:root.mono;font.pixelSize:14;text:"月 蝕    "+String(Math.max(root.idx+1,0)).padStart(2,"0")+" / "+root.reels.length}
            Caption {
                x:26;y:299
                text:root.reel?root.reel.kind:"Локальные обои";color:root.ac;font.pixelSize:15
            }
            Caption {
                x:25;y:325;width:576;elide:Text.ElideRight;font.family:root.serif;font.pixelSize:26
                text:root.reel?root.reel.label:"Текущий фон"
            }
            Hit {onClicked:root.full=true;cursorShape:Qt.PointingHandCursor}
            Rectangle {
                anchors.right:parent.right;anchors.rightMargin:22;y:316
                width:48;height:48;radius:24
                color:bookmark.containsMouse?"#cd232228":"#ad111116"
                border.color:root.heart?root.ac:"#77ffffff"
                Caption {anchors.centerIn:parent;font.pixelSize:27;color:root.heart?root.ac:root.ink;text:root.heart?"♥":"♡";font.family:"DejaVu Sans"}
                Hit {id:bookmark;onClicked:root.favorite()}
            }
        }
        Row {
            x:22;y:432;spacing:16
            Repeater {
                model:[["all","Все"],["steam","Workshop"],["art","Гравюры и фото"],["local","Мои"],["stars","♥  "+root.stars.length]]
                Item {
                    width:tab.implicitWidth+10;height:35
                    visible:modelData[0]==="all" || (modelData[0]==="stars"?true:root.allReels.some(r=>r.group===modelData[0]))
                    Caption {id:tab;anchors.centerIn:parent;text:modelData[1];font.pixelSize:15
                        color:root.group===modelData[0]?root.ac:tabHit.containsMouse?root.ink:root.soft
                        font.weight:root.group===modelData[0]?Font.Bold:Font.Medium}
                    Rectangle {anchors.bottom:parent.bottom;height:2;width:parent.width;color:root.ac;visible:root.group===modelData[0]}
                    Hit {id:tabHit;onClicked:{
                        if(modelData[0]==="stars" && !root.stars.length)root.fault="Нажми ♡ на кадре, чтобы добавить его в избранное"
                        else root.filter(modelData[0])
                    }}
                }
            }
        }
        Row {
            anchors.right:hero.right;y:431;spacing:6
            Repeater {
                model:["←","→"]
                Rectangle {
                    width:44;height:38;radius:7;color:move.containsMouse?"#25ffffff":"transparent"
                    Caption {text:modelData;anchors.centerIn:parent;font.pixelSize:24;color:move.containsMouse?root.ac:root.ink}
                    Hit{id:move;onClicked:root.select(root.idx+(index?1:-1))}
                }
            }
        }
        ListView {
            id:strip;x:20;y:480;width:689;height:89;orientation:ListView.Horizontal;spacing:9
            model:root.reels; clip:true;currentIndex:root.idx
            highlightMoveDuration:root.duration; boundsBehavior:Flickable.StopAtBounds
            delegate:Item {
                width:126;height:85
                Rectangle {anchors.fill:parent;color:root.idx===index?root.ac:"transparent"}
                Image {anchors.fill:parent;anchors.margins:3;source:modelData.cover;sourceSize.width:256
                    fillMode:Image.PreserveAspectCrop;asynchronous:true;opacity:root.idx===index||pick.containsMouse?1:.6
                    Behavior on opacity {NumberAnimation{duration:root.duration}}
                }
                Hit {id:pick;onClicked:root.select(index);onDoubleClicked:{root.select(index);root.apply()}}
                Caption {x:8;y:4;visible:root.stars.includes(modelData.id);text:"♥";color:root.ac;font.pixelSize:20;style:Text.Outline;styleColor:"#90000000"}
            }
            WheelHandler {onWheel:e=>{root.select(root.idx+(e.angleDelta.y<0?1:-1));e.accepted=true}}
        }
        Rectangle {x:22;y:580;width:685;height:1;color:root.line}
        Caption {x:23;y:601;font.pixelSize:14;color:root.soft;text:root.fault || "←  →   Листать      Пробел   Во весь экран      F   В избранное"}
        Caption {
            anchors.right:hero.right;y:600;font.pixelSize:15
            text:"Папка обоев  ↗";color:more.containsMouse?root.ink:root.ac
            Hit{id:more;onClicked:root.details()}
        }
        Rectangle {x:730;y:22;height:610;width:1;color:root.line}
        Item {
            x:759;y:24;width:320;height:607
            Caption {text:"Цвет и движение";font.family:root.serif;font.pixelSize:27}
            Caption {x:286;y:-2;width:38;height:40;text:"×";font.pixelSize:28;color:cross.containsMouse?root.ac:root.soft;horizontalAlignment:Text.AlignHCenter;Hit{id:cross;onClicked:root.closeRequested()}}
            Row {
                y:54;spacing:4
                Repeater {model:[root.ac,root.tone==="ink"?"#bfbbbd":(root.reel && root.reel.alt || Qt.tint(root.ac,"#9fede6dc")),root.ink,"#99939a","#605761","#363038","#242126"]
                    Rectangle {width:index?34:92;height:6;color:modelData}
                }
            }
            Caption {y:86;text:"Палитра"}
            Choice {y:115;field:"tone";options:["С обоев","Тушь","Насыщенная"];values:["film","ink","vivid"]}
            Caption {y:178;text:"Переходы"}
            Choice {y:207;field:"motion";options:["Кино","Быстро","Минимум"];values:["cinema","quick","reduced"]}
            Caption {y:270;text:"Часы на пустом столе"}
            Choice {y:299;field:"clock";options:["Авто","Слева","Справа","Скрыть"];values:["auto","left","right","off"]}
            Column {
                y:350; spacing:0
                SwitchLine {field:"live";label:"Видео Workshop"}
                SwitchLine {field:"vinyl";label:"Винил при воспроизведении"}
                SwitchLine {field:"eco";label:"Пауза видео под окнами"}
                SwitchLine {field:"login";label:"Плавное появление при входе"}
            }
            Caption {y:503;width:318;font.pixelSize:13;color:root.soft;wrapMode:Text.WordWrap
                text:root.reel && root.reel.id==="incoming"?"После применения копия появится в папке обоев.":
                    root.dataSet.videoAvailable?"Видео через mpvpaper. Для сцен и веб-проектов показывается статичное превью.":"Для воспроизведения видео установи mpvpaper. Сейчас доступны статичные кадры."}
            Rectangle {
                id:applyButton;x:0;y:551;width:320;height:54;radius:9
                color:applyHit.containsMouse?Qt.lighter(root.ac,1.12):root.ac
                Caption {anchors.centerIn:parent;color:"#0c0b10";font.weight:Font.Bold;text:root.busy?"Применяю…":"Применить";font.pixelSize:17}
                Hit{id:applyHit;onClicked:root.apply()}
            }
        }
    }
    Rectangle {
        anchors.fill:parent;color:"#09090d"
        visible:opacity>0;enabled:root.full;opacity:root.full?1:0
        Behavior on opacity{NumberAnimation{duration:root.duration}}
        Image {
            id:still;anchors.fill:parent;sourceSize.width:Math.min(3200,root.width)
            fillMode:Image.PreserveAspectCrop;asynchronous:true;retainWhileLoading:true
            source:parent.visible?(root.reel?root.reel.cover:root.dataSet.picture||""):""
        }
        Image {
            id:dial
            objectName:"previewDial"
            property real factor:Math.min(1,root.width/2560,root.height/1440)
            source:root.dialKey ? root.clockImage : ""
            width:464*factor;height:218*factor
            x:root.corner===1 ? parent.width-width-52*factor : 100*factor
            y:root.corner===2 ? parent.height-height-52*factor : 52*factor
            opacity:status===Image.Ready?1:0
            cache:false
            Behavior on x{NumberAnimation{duration:root.duration;easing.type:Easing.OutCubic}}
            Behavior on y{NumberAnimation{duration:root.duration;easing.type:Easing.OutCubic}}
            Behavior on opacity{NumberAnimation{duration:root.duration}}
        }
        MouseArea {anchors.fill:parent;onClicked:root.full=false
            onWheel:e=>{root.select(root.idx+(e.angleDelta.y<0?1:-1));e.accepted=true}}
        Rectangle {
            width:900;height:57;radius:13;color:"#dc101014"
            scale:Math.min(1,parent.width*.56/width)
            transformOrigin:Item.Bottom
            border.color:"#53ffffff";anchors.horizontalCenter:parent.horizontalCenter
            anchors.bottom:parent.bottom;anchors.bottomMargin:36
            Caption {x:20;anchors.verticalCenter:parent.verticalCenter;color:root.ac;font.pixelSize:16
                text:(root.idx+1)+" / "+root.reels.length}
            Caption {x:101;width:265;anchors.verticalCenter:parent.verticalCenter;elide:Text.ElideRight
                text:root.reel?root.reel.label:"Текущий фон";font.family:root.serif;font.italic:true}
            Caption {anchors.verticalCenter:parent.verticalCenter;anchors.right:parent.right;anchors.rightMargin:482
                font.pixelSize:24;color:root.heart?root.ac:root.ink;text:root.heart?"♥":"♡"
                Hit{onClicked:root.favorite()}}
            Rectangle {
                x:439;y:9;width:150;height:39;radius:8;color:moveDial.containsMouse?"#45ffffff":"#20ffffff"
                Caption {anchors.centerIn:parent;font.pixelSize:15;color:root.ac
                    text:root.ownClock?"Часы сцены":("Часы · "+({auto:"авто",left:"слева",right:"справа",off:"выкл"}[root.clock]))}
                Hit{id:moveDial;onClicked:root.moveClock()}
            }
            Caption {anchors.verticalCenter:parent.verticalCenter;anchors.right:parent.right;anchors.rightMargin:182
                text:"Esc   Назад";color:root.soft;Hit{onClicked:root.full=false}}
            Rectangle {width:151;height:39;radius:8;color:root.ac;anchors.right:parent.right;anchors.rightMargin:9;y:9
                Caption {anchors.centerIn:parent;text:"Применить  ↵";font.weight:Font.Bold;font.pixelSize:15;color:"#111014"}
                Hit{onClicked:root.apply()}}
        }
    }
}
