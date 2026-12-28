"use strict";
const data = {
  purposes: {}, topics: [], modules: {}, groupsByTopic: {}, guiFigures: {}, functionInfo: {},
  methods: {}, lessons: {fields:{}}, calls: {groups:{}, steps:{}, functions:{}}
};
const handbook = {
  gui({topic, settings, sections, figures, fields, details, methods}) {
    const k=topic[0];
    data.topics.push(topic);
    data.modules[k]=settings;
    data.groupsByTopic[k]=sections;
    data.functionInfo[k]=details;
    data.methods[k]=methods;
    if(fields)data.lessons.fields[k]=fields;
    Object.assign(data.guiFigures,figures);
  },
  cli({topic,...options}) {Object.assign(data.modules[topic],options)},
  python({topic,examples,step,functions}) {
    data.calls.groups[topic]=examples;
    if(step)data.calls.steps[topic]=step;
    Object.assign(data.calls.functions,functions);
  }
};
