function transform(line) {
    var values = line.split(',');
    var obj = new Object();
    obj.rank = values[0];
    obj.name = values[1];
    obj.country = values[2];
    obj.fetched_date = values[3];
    var jsonString = JSON.stringify(obj);
    return jsonString; // '{"rank":"1","name":"Travis Head","country":"Australia","fetched_date":"2026-01-31"}'
   }