import React, { useState, useRef } from "react";

import {
  View, Text, TouchableOpacity, PanResponder
} from "react-native";

import Svg, {
  Path, Circle, G, Rect, Text as SvgText
} from "react-native-svg";

import geo from "../assets/agri-map.json";

const cities = [
  [34.02,-6.84,"Rabat"],
  [33.57,-7.59,"Casablanca"],
  [31.63,-7.98,"Marrakech"],
  [34.03,-5.00,"Fes"],
  [33.89,-5.55,"Meknes"],
  [35.76,-5.83,"Tanger"],
  [30.43,-9.60,"Agadir"],
  [32.34,-6.35,"Beni Mellal"],
  [31.96,-6.57,"Azilal"],
  [34.26,-6.58,"Kenitra"],
  [34.68,-1.91,"Oujda"],
  [32.30,-9.24,"Safi"],
  [30.93,-6.94,"Ouarzazate"],
  [33.23,-8.50,"El Jadida"],
  [35.59,-5.36,"Tetouan"],
  [32.88,-6.91,"Khouribga"],
  [31.51,-9.76,"Essaouira"],
  [30.47,-8.88,"Taroudant"],
  [28.99,-10.06,"Guelmim"],
  [27.15,-13.20,"Laayoune"],
  [23.68,-15.96,"Dakhla"]
];

export default function AgriculturalMap({
  location = null,
  province = ""
}) {

  const [zoom, setZoom] = useState(1);
  const [offset, setOffset] = useState({x:0,y:0});
  const [size, setSize] = useState({width:360,height:350});

  const start = useRef({x:0,y:0});

  const width = 360;
  const height = 350;

  const west = location ? location.longitude - 2 : -18;
  const east = location ? location.longitude + 2 : -0.5;
  const south = location ? location.latitude - 1.8 : 20;
  const north = location ? location.latitude + 1.8 : 36.5;

  const viewWidth = width / zoom;
  const viewHeight = height / zoom;

  const viewX = (width-viewWidth)/2 + offset.x;
  const viewY = (height-viewHeight)/2 + offset.y;

  const pan = PanResponder.create({

    onMoveShouldSetPanResponder: (_,g) =>
      Math.abs(g.dx) + Math.abs(g.dy) > 5,

    onPanResponderGrant: () => {
      start.current = {...offset};
    },

    onPanResponderMove: (_,g) => {

      const scale = Math.min(
        size.width/viewWidth,
        size.height/viewHeight
      );

      setOffset({
        x: start.current.x - g.dx/scale,
        y: start.current.y - g.dy/scale
      });
    }
  });

  function point(lon,lat) {
    return [
      (lon-west)/(east-west)*width,
      (north-lat)/(north-south)*height
    ];
  }

  function ringPath(ring) {
    return ring.map(([lon,lat],i) => {
      const [x,y] = point(lon,lat);
      return `${i===0?"M":"L"} ${x} ${y}`;
    }).join(" ")+" Z";
  }

  function geometryPath(geometry) {

    if(geometry.type==="Polygon")
      return geometry.coordinates.map(ringPath).join(" ");

    if(geometry.type==="MultiPolygon")
      return geometry.coordinates.map(
        polygon=>polygon.map(ringPath).join(" ")
      ).join(" ");

    return "";
  }

  function control(title,action) {
    return (
      <TouchableOpacity
        accessibilityRole="button"
        onPress={action}
        style={{
          backgroundColor:"white",
          borderWidth:1,
          borderColor:"#CED7CA",
          padding:10,
          borderRadius:5,
          marginRight:8
        }}>
        <Text style={{
          color:"#244B35",
          fontWeight:"700",
          fontSize:15
        }}>{title}</Text>
      </TouchableOpacity>
    );
  }

  return (

    <View style={{
      backgroundColor:"white",
      padding:15,
      borderRadius:10,
      marginVertical:15,
      borderWidth:1,
      borderColor:"#DFE3DB"
    }}>

      <Text style={{
        fontSize:20,
        color:"#244B35",
        fontWeight:"600",
        marginBottom:15
      }}>
        {location ? "Votre territoire agricole" : "Le Maroc agricole"}
      </Text>

      <View style={{
        flexDirection:"row",
        flexWrap:"wrap",
        marginBottom:12
      }}>

        {control("+",()=>setZoom(z=>Math.min(12,z*1.4)))}

        {control("-",()=>setZoom(z=>Math.max(1,z/1.4)))}

        {control("Recentrer",()=>{
          setZoom(1);
          setOffset({x:0,y:0});
        })}

      </View>

      <View
        {...pan.panHandlers}
        onLayout={e=>setSize(e.nativeEvent.layout)}
        style={{
          height:350,
          backgroundColor:"#DCEAF0",
          overflow:"hidden",
          borderRadius:8
        }}>

        <Svg
          width="100%"
          height="100%"
          viewBox={`${viewX} ${viewY} ${viewWidth} ${viewHeight}`}>

          {geo.features.map((feature,index)=>(
            <Path
              key={index}
              d={geometryPath(feature.geometry)}
              fill="#D9E5C9"
              fillRule="evenodd"
              stroke="#879B7D"
              strokeWidth={0.7/zoom}
            />
          ))}

          {cities.map(([lat,lon,name],i)=>{

            const [x,y] = point(lon,lat);

            if(!location && zoom<1.5 &&
              !["Rabat","Casablanca","Marrakech",
                "Fes","Agadir","Tanger","Oujda",
                "Laayoune","Dakhla"].includes(name))
                return null;

            return (
              <G key={i}>
                <Circle cx={x} cy={y}
                  r={2.5/zoom}
                  fill="#244B35"/>

                <SvgText
                  x={x+5/zoom}
                  y={y-5/zoom}
                  fontSize={10/zoom}
                  fontWeight="bold"
                  fill="#244B35">
                    {name}
                </SvgText>
              </G>
            );
          })}

          {location && (()=>{
            const [x,y] = point(
              location.longitude,
              location.latitude
            );

            return (
              <G>
                <Circle cx={x} cy={y}
                  r={13/zoom}
                  fill="#B56E35"
                  opacity={0.25}/>

                <Circle cx={x} cy={y}
                  r={6/zoom}
                  fill="#B56E35"
                  stroke="white"
                  strokeWidth={1.5/zoom}/>

                <SvgText
                  x={x}
                  y={y+20/zoom}
                  textAnchor="middle"
                  fontSize={12/zoom}
                  fontWeight="bold"
                  fill="#99501C">
                  {province}
                </SvgText>
              </G>
            );
          })()}

        </Svg>

      </View>

      <Text style={{
        fontSize:12,
        color:"#68756B",
        marginTop:12
      }}>
        Zoom : {zoom.toFixed(1)}x - Deplacez la carte avec le doigt
      </Text>

      <Text style={{
        fontSize:10,
        color:"#68756B",
        marginTop:5
      }}>
        Natural Earth - Localisation indicative
      </Text>

    </View>
  );
}
